# privacy-aware-social-robot

An [Ohbot](https://www.ohbot.co.uk) head delivers appointment reminders aloud or privately on a
**Bangle.js** watch. For a sensitive reminder, the owner chooses whether the robot says it aloud,
asks on the watch each time a visitor is detected, or remembers the answer for that visitor. Face
and voice are compared as embeddings on the laptop. Camera frames and audio are discarded. A
researcher dashboard shows each pipeline step live and lets you swap the model at each stage.
Recorded WAV files and image folders can replace the microphone and camera to repeat an
experiment on the same input.

**Documentation:** <https://aroosa-batool.github.io/privacy-aware-social-robot/> (dashboard tour,
hardware setup, privacy model, every command and setting, design decisions).


## Requirements

- macOS (tested on Apple Silicon) and [uv](https://docs.astral.sh/uv/) (it installs Python 3.12)
- Ohbot head, Bangle.js 1 watch, a camera and microphone
- Node.js, only to install the watch app ([bangle/README.md](bangle/README.md))

Hardware walkthrough: [docs/HARDWARE_SETUP.md](docs/HARDWARE_SETUP.md).

## Installation

```bash
uv sync --locked                     # Python environment with everything the robot needs
uv run pasr models download          # one-time weight download (the only network access)
```

## First run

```bash
uv run pasr hardware list            # serial ports, microphones, speakers, cameras, watches
uv run pasr config set hardware.speaker.output_device "MacBook Air Speakers"
uv run pasr hardware check           # move the head, speak, grab a frame, listen, ping the watch
uv run pasr setup                    # register the owner, enrol face and voice, two questions
uv run pasr calibrate voice --others 1 --apply   # measure the owner against another person
uv run pasr reminder add "doctor's appointment at 2pm"   # today, or tomorrow once 2pm has passed
uv run pasr run                      # or: uv run pasr dashboard  (http://localhost:8501)
```

Download the models before `setup`: enrolment turns your face and voice into embeddings with them.

The same steps in the dashboard (`uv run pasr dashboard`):

1. **Settings › Setup:** scan and test devices, install the models.
2. **Settings › Models:** choose the model for each stage.
3. **Start robot** (top right), then **Profile:** enrol face and voice, make the privacy choices.
   Calibrate on **Settings › Calibration**.
4. **Home › Reminders:** add a reminder, a **Quick test**, or one **by voice**. **Home** shows the
   pipeline live.

## How it works

- **Profile:** the owner enrols once and chooses how the room may be checked (microphone, camera,
  both or none) and what to do with sensitive reminders (always say, always ask, ask once and remember).
- **Reminders:** typed or dictated. A local classifier labels each as sensitive or not.
- **Watch check:** the watch must answer before sensing and before speaking. Otherwise the robot
  tries private delivery, then records the reminder as missed.
- **Room check:** for sensitive reminders, the robot listens first, then uses the camera to look
  for other people, starting up to seven minutes early.
- **Consent memory:** answers are stored per visitor's face or voice record. A refusal wins.
  Answers can be withdrawn and visitors forgotten.

**Live view** (off by default) opens a laptop window showing each analysed frame with labelled
faces, the microphone level and voice matches. Enable it in the dashboard top bar, with
`--live-view`, or with `uv run pasr config set live_view.enabled true`.

More: [architecture](docs/ARCHITECTURE.md) · [privacy](docs/PRIVACY.md) ·
[watch protocol](docs/WATCH_PROTOCOL.md) · [design decisions](docs/adr/)

## Commands

| Command | What it does |
|---|---|
| `pasr setup [--no-face] [--no-voice] [--live-view]` | Registers the owner, enrols face and voice, and asks the two privacy questions |
| `pasr calibrate face\|voice [--others N] [--apply] [--wav F…] [--images DIR…] [--fast] [--live-view]` | Measures how similar the owner is to other people, then suggests (and with `--apply` saves) a threshold |
| `pasr hardware list` · `check [--device D]` | Finds and tests the devices |
| `pasr models status` · `download [--kind K]` | Shows or downloads the local model weights |
| `pasr run [--profile FILE] [--live-view]` | Runs the robot until you press Ctrl+C |
| `pasr dashboard` | Opens the researcher dashboard |
| `pasr reminder add TEXT [--date D] [--sensitive/--not-sensitive]` · `list` · `delete ID` | Adds, lists and deletes reminders |
| `pasr consent list` · `delete-last [--hard]` | Shows or takes back remembered consent answers |
| `pasr reset [--delete-owner/--keep-owner] [--purge-log]` | Resets the app |
| `pasr config show --level basic\|advanced` · `set KEY VALUE` · `diff` · `dump` · `reset` | Reads and changes settings |

Settings layer from lowest to highest priority: [config/default.yaml](config/default.yaml), an
optional `--profile` YAML, dashboard/CLI changes (`data/settings.json`), `.env` /
`PASR__GROUP__FIELD` variables ([.env.example](.env.example)), then command-line flags.

## Project layout

```
src/pasr/        Python package (domain, settings, perception, hardware, storage, live,
                 orchestration, apps/reminder, dashboard, cli)
config/          default.yaml (generated reference), profiles/
bangle/          Bangle.js 1 watch app (Espruino JavaScript)
docs/            architecture, privacy, watch protocol, hardware, decision records (adr/)
website/         documentation site for GitHub Pages (website/README.md)
tests/           unit/, component/, scenarios/, dashboard/ (stand-in devices in support/),
                 hardware/ (-m hardware), models/ (-m models)
research/        prototype results rebuilt from archived logs (research/README.md)
survey/          online study questionnaire and analysis (survey/analysis/README.md)
data/, models/   runtime database/settings and downloaded weights; git-ignored
```

## Development

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
uv run pre-commit install            # run the same checks on every commit
```

Default tests need no robot: they use stand-in devices from `tests/support/` on a virtual clock.
With the robot connected, run `PASR_HW_TESTS=1 uv run pytest -m hardware`. CI runs the checks on
Ubuntu and macOS, plus the watch app syntax check and the survey statistics tests.

## Thesis results

**Survey analysis** runs in its own pinned environment and needs the questionnaire export at
`survey/results-survey841423.csv` (not in the repository; see
[survey/analysis/README.md](survey/analysis/README.md)):

```bash
uv run --no-project --python 3.12.15 --with-requirements survey/analysis/requirements-analysis.txt \
  python survey/analysis/analyze_survey.py
# statistics tests (no data needed)
uv run --no-project --python 3.12.15 --with-requirements survey/analysis/requirements-analysis.txt \
  python -m unittest discover -s survey/analysis -p "test_*.py"
```

**Prototype results** are rebuilt from the archived database and logs with
`research/prototype_results.py`; see [research/README.md](research/README.md).

**Source ZIP** with the research data excluded:
`git archive --format=zip --prefix=privacy-aware-robot/ -o ../privacy-aware-robot-source.zip HEAD`

## License

The software is available under the [MIT licence](LICENSE). The questionnaire’s terms of
participation identify the University of Siegen as the copyright holder for the study materials,
including its questions and illustrations. The blank questionnaire and print-out are included
for examination of the thesis. Downloaded model weights have [separate licences](docs/PRIVACY.md#models-and-licences).
