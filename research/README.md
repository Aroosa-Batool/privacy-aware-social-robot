# Prototype results

`prototype_results.py` rebuilds the prototype results from the archived logs. It uses only the
standard library. Run it from the repository root with the archived database and the directory
of earlier runtime CSV logs. It prints JSON to standard output. Omit `--legacy-logs` to report
just the final prototype.

```sh
python3 research/prototype_results.py --database /path/to/pasr.db --legacy-logs /path/to/earlier/state/logs
```

## Notes on the inputs

Use a closed, checkpointed copy of the development database. A new runtime database contains
different runs. The report counts one comparison per face detection or speech segment, and one
run per (session, reminder) pair. Acceptance means the robot labelled the input as the owner.
For the face-cutoff comparison, the 0.85 calibration is event 370 and the first runtime restart
after the documented restoration to 0.40 is event 1892. Earlier runs did not save a full
configuration. The original CSV logs record rounded scores and the actual decisions separately. The report
also recalculates Figure 3.7 from the saved enrolments and outputs the two cosine scores.

In the four demonstrations (reminders 154–157), the same volunteer was physically present.
The operator mistakenly left the “pictures and recordings” label selected. It was recorded
in `flow.started` for all four runs. This label describes the operator's selection. The camera
and microphone work identically in both positions. Use the recorded matches, watch answers
and deliveries to reconstruct Table 5.1. The physical-watch display-error checks with
simulated visitors took place later. The source includes that correction under version 0.1.0.

## Source distribution

The source ZIP runs the software tests with stand-in devices. The development checkout also
contains archived research inputs. For the full numerical reproduction, supply the survey export
and its participant-level coding file separately, along with the database and earlier CSV logs
described above. The [survey analysis README](../survey/analysis/README.md) gives their expected
locations.
