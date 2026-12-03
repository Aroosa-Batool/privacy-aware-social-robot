# Ohbot disclosure-policy study (LimeSurvey 841423)

The questionnaire export contains 284 records. The 34 submitted questionnaires supply 102 participant–policy records. A means disclose without asking, B means ask every time and C means ask once and remember. The same 34 participants supplied all three ratings for every score. A participant's ratings of a story enter the main analysis only when they answered that story's manipulation check correctly: 32 participants for A, 29 for B and 31 for C. The same analysis with all 34 completers is a robustness check.

| Instrument | Participant score | Scoring |
|---|---|---|
| MDMT v2 | Reliable, Competent, Ethical, Sincere, Benevolent | Mean of four 0–7 items per subscale. The survey omitted the optional *Does not fit* response. |
| MDMT v2 | Performance trust and moral trust | Performance averages Reliable and Competent (8 items). Moral averages Ethical, Sincere and Benevolent (12 items). |
| UEQ-S | Pragmatic and hedonic quality | Subtract 4 from each response. Average items 1–4 and 5–8 separately. Both scales range from −3 to +3. |
| PSI | Social Competence subscale (SOC) | Average SOC1–4 after reversing SOC3 as 8 minus the response on the adapted 1–7 scale. |

All constituent items are required. Descriptive statistics use every included score for a policy. Each paired test uses the participants included for both policies (28 for B−A, 30 for C−A and 27 for C−B), and each Friedman test the 27 included for all three. The original instruments and scoring rules are cited in the thesis. [MDMT paper](https://arxiv.org/abs/2311.14887) · [MDMT v2 scoring guide](https://research.clps.brown.edu/SocCogSci/Measures/MDMT_v2_%282025%29_Full_scale.pdf) · [UEQ-S paper](https://doi.org/10.9781/ijimai.2017.09.001) · [PSI paper](https://doi.org/10.1145/3415139) · [PSI scoring key](https://ipip.ori.org/PSIScalesandScoring.htm)

## Files

| File | Content |
|---|---|
| `../limesurvey_survey_841423.lss` | The questionnaire as exported from LimeSurvey: every question, answer option and the terms of participation. |
| `../study.pdf` | A print-out of the questionnaire as participants saw it, with the illustrated stories. |
| `analyze_survey.py` | Scoring, statistics and tables. |
| `render_figures.py` | The six figures, the four appendix tables and the robustness table. |
| `test_study_statistics.py` | Tests of the exact signed-rank test, the handling of a missing policy score, the Holm adjustment, the rank counts and the rounding of table cells. |
| `codebook.csv`, `codebook_definitions.csv` | The codes assigned to the optional comments, and their definitions. |
| `export_columns.csv` | Column codes for an export that carries question texts only. |
| `requirements-analysis.txt` | The pinned versions the thesis results were computed with. |

## Reproduce the results

The analysis has its own pinned environment, separate from the robot's. With [uv](https://docs.astral.sh/uv/), run this from the robot repository root:

```sh
uv run --no-project --python 3.12.15 --with-requirements survey/analysis/requirements-analysis.txt \
  python survey/analysis/analyze_survey.py
```

The verified Python version is 3.12.15. With pip, run

```sh
python -m pip install -r survey/analysis/requirements-analysis.txt
python survey/analysis/analyze_survey.py
```

For a full reproduction from the source ZIP, place the separately supplied coding file at `survey/analysis/codebook.csv`. The qualitative code counts require that file. The quantitative results require the questionnaire export.

The script reads `survey/results-survey841423.csv` and accepts another path to a LimeSurvey CSV as its argument. It reads the export locally and drops the IP column. The ignored `out/` directory holds participant scores and free text alongside the aggregate results. The questionnaire export and participant-level files stay in the research workspace, so they are not part of the repository. With the pinned versions, a rerun reproduces the result tables in `out/` exactly. The figures are drawn from those tables, so they show the same values; their files can differ by a few bytes on another system.

The statistics tests need no data:

```sh
uv run --no-project --python 3.12.15 --with-requirements survey/analysis/requirements-analysis.txt \
  python -m unittest discover -s survey/analysis -p "test_*.py"
```

To regenerate the six figures and editable appendix tables from the saved result tables and copy the publication assets into the adjacent thesis project, run:

```sh
uv run --no-project --python 3.12.15 --with-requirements survey/analysis/requirements-analysis.txt \
  python survey/analysis/render_figures.py --thesis-dir ../write-up
```

## Statistical outputs

- The score file contains one row per respondent and policy. The descriptive export gives the sample SD, median, mean, unadjusted 95% Student *t* interval for each policy mean, and Cronbach’s alpha calculated across the constituent items within policy.
- The omnibus export gives ten tie-corrected Friedman tests with two degrees of freedom, the raw and ten-test Holm *p* values, and Kendall’s *W*.
- The paired export compares B−A, C−A and C−B for each score. Two-sided Wilcoxon signed-rank tests omit zero differences and assign tied magnitudes their average ranks. The null distribution counts all possible sign assignments to the nonzero differences. Integer item sums preserve ties in fractional score means. Each row gives the paired sample, the count of nonzero differences, the median change in score points, and raw and 30-test Holm *p* values. Figures use the full-precision adjusted results and show .0496 where three decimals would display .050.
- The rankings export counts each option at every rank in complete ballots, including zero counts. The three sensing options and four handling options each have 34 complete ballots. Individual privacy, social appropriateness, control, acceptability, intention-to-use and sensitivity responses are reported descriptively.
- The agreement figure counts respondents who selected *Somewhat agree*, *Agree* or *Strongly agree* for control (CTL), acceptability (ACC) and intention to use (INT) under each policy. Because each policy can include a different number of participants, the bars show percentages and the labels show agreed / included. The response-category counts for these items are in **context_response_counts.csv**.

The instrument outputs are **measure_descriptives.csv**, **policy_omnibus.csv** and **policy_pairs.csv**. Files ending in **_all_completers** hold the robustness check with all 34 completers, and **study_robustness.tex** sets its paired comparisons beside the main analysis. The contextual response counts use the same included ratings as the main analysis. The rankings are in **ranking_counts.csv**. The publication figures are **fig_mdmt_subscales**, **fig_mdmt_factors**, **fig_ueqs**, **fig_psi_soc**, **fig_agreement** and **fig_rankings**. The renderer creates vector PDFs, PNG previews and the four labelled LaTeX tables in **study_instruments.tex**. The cells of both table files show two decimals (three for Kendall’s *W*) and round an exact half away from zero, so a median of 3.125 appears as 3.13. The CSV files keep full precision.

## Optional comments

The codebook records the codes assigned to each of 34 answers from 20 completers. Its accompanying definitions describe each code. The main script reports counts by answer and by participant. A completed independent second-coder sheet can also be used to calculate agreement. Free text and coding sheets are local research data.
