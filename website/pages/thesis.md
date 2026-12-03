---
title: The Master's thesis
nav: The thesis
description: PASR is the software of Aroosa Batool's Master's thesis in Computer Science at the University of Siegen, written in the Ubiquitous Computing group and supervised by Univ.-Prof. Dr. Kristof Van Laerhoven and Atikkhan Nilgar.
---

::thesis-logos

## About the thesis

::thesis-facts

## What it investigates

A robot that reminds its owner of appointments will sometimes have something private to say while
another person is in the room. If the owner allows the reminder to be spoken on one visit,
should the robot ask again when the visitor returns? The thesis compares repeated requests with
automatic reuse of the owner's earlier answer.

The same volunteer took part in person in all four prototype demonstrations. The robot first
asked for permission after detecting the volunteer's face and then after hearing their voice.
When those records matched again, it reused the owner's approval for the face and refusal for
the voice.

People's perceptions come from a separate **online study**. 34 participants took the owner's
role and rated three illustrated stories, one for each policy below. They did not use the robot.
They also ranked three ways of noticing a visitor (microphone only, camera only, or microphone
first and then camera) and four ways of handling a private reminder. The analysis of that study
is described in [`survey/analysis/README.md`](gh:survey/analysis/README.md).

## The three policies in the software

Each story showed one disclosure policy. The same policies can be chosen on the dashboard's
[Profile](/dashboard/profile) page or in a [profile](/research/profiles) file:

| Story | What the robot does | Setting |
|---|---|---|
| **A: disclose without asking** | Bypasses sensing and asks for no permission. Speech requires a fresh watch connection check. | `privacy.disclosure_policy: always_disclose` |
| **B: ask every time** | For a sensitive reminder, asks when it detects a visitor or sensing is disabled. The answer applies to this reminder. | `privacy.disclosure_policy: always_ask` |
| **C: ask once and remember** | For a sensitive reminder, a stored refusal takes priority. With a matching approval for every detected visitor, speech is permitted. Otherwise a visitor without an answer triggers a prompt. | `privacy.disclosure_policy: ask_once_per_bystander` |

How the robot looks for other people is a separate setting, `privacy.detection_modality`:
`audio_only`, `camera_only`, `audio_and_camera` or `none`.

What the robot did in each run (who it detected, what it asked, how it delivered each
reminder) is recorded as labels and numbers in the [event log](/research/event-log). See
[Run experiments](/research/overview) for running the robot under fixed conditions.

## Cite this work

```bibtex
@mastersthesis{batool2026consent,
  author = {Aroosa Batool},
  title  = {From Consent to Privacy Management: Investigating Users' Perceptions of a
            Social Robot That Remembers Their Privacy Preferences for Sensitive
            Information Disclosure},
  school = {University of Siegen},
  type   = {Master's thesis},
  year   = {2026},
  note   = {Ubiquitous Computing group, Department of Electrical Engineering and
            Computer Science. Software:
            https://github.com/Aroosa-Batool/privacy-aware-social-robot},
}
```

:::note About the logos
The logos belong to the University of Siegen, its School of Science and Technology (Faculty IV)
and the Ubiquitous Computing group, and show where the thesis was written. The Department of
Electrical Engineering and Computer Science has no logo of its own; its pages carry the faculty's
mark.
:::
