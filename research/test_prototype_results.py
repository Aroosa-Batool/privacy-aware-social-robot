"""Edge cases in the reconstruction of the archived prototype runs."""

import csv

import pytest
from prototype_results import comparison_summary, current_prototype, earlier_prototype


def test_counts_runs_and_keeps_recorded_decisions():
    rows = [
        {"session_id": session, "reminder_id": reminder, "identity": identity, "score": score}
        for session, reminder, identity, score in [
            ("a", 1, "owner", 0.9),
            ("a", 1, "owner", 0.8),
            ("a", 2, "new_bystander", 0.2),
            ("b", 1, "known_bystander", 0.3),
        ]
    ]
    assert comparison_summary(rows) == {
        "runs": 3,
        "comparisons": 4,
        "accepted_as_owner": 2,
        "accepted_range": [0.8, 0.9],
        "rejected_range": [0.2, 0.3],
    }


def test_legacy_rounded_scores_and_interleaved_threads(tmp_path):
    with (tmp_path / "run.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["thread", "event", "function", "message"])
        writer.writerows(
            [
                ["a", "enter", "identify_bystander_averaged", ""],
                ["b", "enter", "identify_people_in_frames", ""],
                ["a", "owner_match", "match", "owner match sim=0.730 threshold=0.73 -> False"],
                ["b", "owner_match", "match", "owner match sim=0.729 threshold=0.50 -> True"],
                ["a", "exit", "identify_bystander_averaged", ""],
                ["b", "exit", "identify_people_in_frames", ""],
            ]
        )
    report = earlier_prototype(tmp_path)
    assert report["logs_with_comparisons"] == 1
    assert report["by_modality"] == {
        "face": {"accepted": 1, "rejected": 0, "thresholds": [0.5]},
        "voice": {"accepted": 0, "rejected": 1, "thresholds": [0.73]},
    }


def test_requires_closed_database_snapshot(tmp_path):
    path = tmp_path / "test.db"
    with pytest.raises(FileNotFoundError):
        current_prototype(path)
    assert not path.exists()
    path.touch()
    (tmp_path / "test.db-wal").write_bytes(b"pending")
    with pytest.raises(ValueError, match="checkpointed"):
        current_prototype(path)
