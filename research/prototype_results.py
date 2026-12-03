"""Reproduce Chapters 3 and 5 from the archived prototype logs. Python standard library only."""

import argparse
import csv
import json
import re
import sqlite3
import struct
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from math import hypot
from pathlib import Path

DEMO_REMINDERS = (154, 155, 156, 157)
FACE_CALIBRATION = 370  # Saved 0.85 with five owner samples.
FACE_RESTART = 1892  # First runtime start after the documented reset to 0.40.


def records(db, sql, parameters=()):
    return [dict(row) for row in db.execute(sql, parameters)]


def score_range(values):
    return [min(values), max(values)] if values else None


def comparison_summary(rows):
    accepted = [row["score"] for row in rows if row["identity"] == "owner"]
    rejected = [row["score"] for row in rows if row["identity"] != "owner"]
    return {
        "runs": len({(row["session_id"], row["reminder_id"]) for row in rows}),
        "comparisons": len(rows),
        "accepted_as_owner": len(accepted),
        "accepted_range": score_range(accepted),
        "rejected_range": score_range(rejected),
    }


def recognition(db):
    rows = records(
        db,
        """SELECT id, session_id, reminder_id, type,
                  json_extract(payload, '$.identity') AS identity,
                  json_extract(payload, '$.similarity') AS score
           FROM event_log WHERE type IN ('perception.face', 'perception.voice')""",
    )
    faces = [row for row in rows if row["type"] == "perception.face"]
    voices = [row for row in rows if row["type"] == "perception.voice"]
    markers = records(
        db,
        """SELECT type, json_extract(payload, '$.threshold') AS cutoff FROM event_log
           WHERE id IN (?, ?) ORDER BY id""",
        (FACE_CALIBRATION, FACE_RESTART),
    )
    if markers != [
        {"type": "identity.calibrated", "cutoff": 0.85},
        {"type": "runtime.started", "cutoff": None},
    ]:
        raise ValueError("The face calibration and restart do not match the thesis snapshot.")
    return {
        "all": comparison_summary(rows),
        "face": comparison_summary(faces),
        "voice": comparison_summary(voices),
        "face_before_calibration": comparison_summary(
            [r for r in faces if r["id"] < FACE_CALIBRATION]
        ),
        "face_at_0.85": comparison_summary(
            [r for r in faces if FACE_CALIBRATION < r["id"] < FACE_RESTART]
        ),
        "face_after_reset_to_0.40": comparison_summary(
            [r for r in faces if r["id"] > FACE_RESTART]
        ),
        "saved_calibrations": [
            {"id": row["id"], "ts": row["ts"], **json.loads(row["payload"])}
            for row in db.execute(
                "SELECT id, ts, payload FROM event_log WHERE type='identity.calibrated' ORDER BY id"
            )
        ],
    }


def demonstrations(db):
    output = []
    for reminder in DEMO_REMINDERS:
        row = db.execute(
            "SELECT due_at, created_at, sensitivity_source FROM reminder WHERE id=?", (reminder,)
        ).fetchone()
        if row is None:
            raise ValueError(f"Missing demonstration reminder {reminder}.")
        lead = datetime.fromisoformat(row["due_at"]) - datetime.fromisoformat(row["created_at"])
        events = records(
            db,
            """SELECT e.type, e.payload, b.label FROM event_log e
               LEFT JOIN bystander b ON b.id=e.bystander_id WHERE e.reminder_id=? ORDER BY e.id""",
            (reminder,),
        )
        selected = {
            "flow.started",
            "perception.voice",
            "perception.face",
            "perception.face_studied",
            "perception.voice_pooled",
            "consent.requested",
            "consent.answered",
            "bystander.enrolled",
            "reminder.delivered",
        }
        trace = [
            {"event": e["type"], "visitor_record": e["label"], **json.loads(e["payload"])}
            for e in events
            if e["type"] in selected
        ]
        output.append(
            {
                "reminder": reminder,
                "lead_seconds": round(lead.total_seconds()),
                "sensitivity_source": row["sensitivity_source"],
                "events": trace,
            }
        )
    return output


def enrolled_scores(db):
    """Recalculate Figure 3.7 with the saved enrolments, without returning vectors."""

    def normalise(values):
        norm = hypot(*values)
        if not norm:
            raise ValueError("A stored embedding has zero length.")
        return tuple(value / norm for value in values)

    def unpack(row):
        return normalise(struct.unpack(f"<{row['dim']}f", row["vector"]))

    output = []
    visitors = db.execute(
        """SELECT b.label, e.modality, e.model, e.dim, e.vector
           FROM bystander_embedding e JOIN bystander b ON b.id=e.bystander_id ORDER BY e.id"""
    )
    for visitor in visitors:
        owners = [
            unpack(row)
            for row in db.execute(
                """SELECT dim, vector FROM owner_embedding WHERE modality=? AND model=? AND dim=?
                   ORDER BY id""",
                (visitor["modality"], visitor["model"], visitor["dim"]),
            )
        ]
        if not owners:
            raise ValueError("A stored visitor embedding has no matching owner enrolment.")
        probe = unpack(visitor)
        if visitor["modality"] == "voice":
            # A normalised sum has the same direction as the normalised mean.
            owners = [normalise(tuple(map(sum, zip(*owners, strict=True))))]
        score = max(sum(x * y for x, y in zip(probe, other, strict=True)) for other in owners)
        output.append(
            {"visitor_record": visitor["label"], "modality": visitor["modality"], "score": score}
        )
    return output


def current_prototype(path):
    path = path.resolve(strict=True)
    # immutable=1 opens a stand-alone snapshot without creating SQLite sidecar files.
    for suffix in ("-wal", "-journal"):
        sidecar = path.with_name(path.name + suffix)
        if sidecar.exists() and sidecar.stat().st_size:
            raise ValueError("Supply a closed, checkpointed database snapshot.")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.row_factory = sqlite3.Row
        return {
            "recognition": recognition(db),
            "classifier": records(
                db,
                """SELECT sensitivity_source, sensitive, COUNT(*) AS reminders,
                              MIN(sensitivity_score) AS minimum, MAX(sensitivity_score) AS maximum
                       FROM reminder GROUP BY sensitivity_source, sensitive
                       ORDER BY sensitivity_source, sensitive""",
            ),
            "distinct_zero_shot_titles": db.execute(
                """SELECT COUNT(DISTINCT lower(trim(title))) FROM reminder
                   WHERE sensitivity_source='zero_shot'"""
            ).fetchone()[0],
            "owner_templates": records(
                db,
                """SELECT modality, model, dim, COUNT(*) AS samples FROM owner_embedding
                       GROUP BY modality, model, dim ORDER BY modality""",
            ),
            "saved_visitor_scores_against_owner": enrolled_scores(db),
            "voice_pooling_149": [
                {"event": r["type"], "group": r["bystander_id"], **json.loads(r["payload"])}
                for r in db.execute(
                    """SELECT type, bystander_id, payload FROM event_log WHERE reminder_id=149
                       AND type IN ('perception.voice','perception.voice_pooled') ORDER BY id"""
                )
            ],
            "demonstrations": demonstrations(db),
        }


def earlier_prototype(directory):
    files = sorted(directory.glob("*.csv"))
    if not files:
        raise ValueError(f"No earlier runtime CSV logs found in {directory}.")
    counts = Counter()
    matched_files = set()
    thresholds = defaultdict(set)
    cameras = set()
    models = set()
    for path in files:
        stacks = defaultdict(list)
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not {"thread", "event", "function", "message"} <= set(reader.fieldnames or []):
                raise ValueError(f"{path.name} is not an earlier prototype runtime log.")
            for row in reader:
                stack = stacks[row["thread"]]
                event, function, message = row["event"], row["function"], row["message"]
                if event == "enter":
                    stack.append(function)
                elif event == "exit" and function in stack:
                    while stack.pop() != function:
                        pass
                elif event == "device_selected" and function == "open_camera":
                    cameras.add(message)
                elif event == "model_loaded":
                    models.add(message)
                elif event == "owner_match":
                    match = re.fullmatch(
                        r"owner match sim=[-\d.]+ threshold=([\d.]+) -> (True|False)", message
                    )
                    modalities = [
                        name
                        for name, caller in (
                            ("face", "identify_people_in_frames"),
                            ("voice", "identify_bystander_averaged"),
                        )
                        if caller in stack
                    ]
                    if not match or len(modalities) != 1:
                        raise ValueError(
                            f"Unrecognised owner comparison in {path.name}:{reader.line_num}"
                        )
                    modality = modalities[0]
                    matched_files.add(path)
                    thresholds[modality].add(float(match[1]))
                    # The decision used full precision. Printed scores were rounded.
                    counts[modality, match[2]] += 1
    return {
        "runtime_logs": len(files),
        "logs_with_comparisons": len(matched_files),
        "comparisons": sum(counts.values()),
        "camera_openings": sorted(cameras),
        "model_loads": sorted(models),
        "by_modality": {
            name: {
                "accepted": counts[name, "True"],
                "rejected": counts[name, "False"],
                "thresholds": sorted(values),
            }
            for name, values in sorted(thresholds.items())
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, required=True, help="archived thesis SQLite database"
    )
    parser.add_argument("--legacy-logs", type=Path, help="directory of earlier runtime CSV logs")
    args = parser.parse_args()
    try:
        report = {"final_prototype": current_prototype(args.database)}
        if args.legacy_logs is not None:
            report["earlier_prototype"] = earlier_prototype(args.legacy_logs)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
