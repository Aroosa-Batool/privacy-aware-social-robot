"""Render the study plots and appendix tables from the scored survey exports."""

import argparse
import shutil
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd


OUT = Path(__file__).resolve().parent / "out"
POLICIES = {
    "A": ("No consent", "#5596c7"),
    "B": ("Always ask for consent", "#e48d53"),
    "C": ("Ask for consent once and remember", "#50aa8d"),
}
# Two-line policy names for narrow axis labels and table cells.
POLICY_LINES = {"A": ["No consent"], "B": ["Always ask", "for consent"],
                "C": ["Ask for consent", "once and remember"]}
RANK_COLOURS = ["#205f73", "#77adb6", "#e5c9a7", "#ac6548"]
# Width of \linewidth in the thesis (15 cm). Figures are drawn at this width so that
# LaTeX does not scale them and the font sizes below are the printed sizes (at least 8 pt).
PRINT_WIDTH = 5.91
MDMT_CITE = "malle2023mdmt,ullman2023mdmt"
# group -> title, axis label, scale endpoints, instrument citations
INSTRUMENTS = {
    "mdmt_subscales": ("MDMT v2 trust subscales", "MDMT v2 subscale score", (0, 7), MDMT_CITE),
    "mdmt_factors": ("MDMT v2 trust factors", "MDMT v2 factor score", (0, 7), MDMT_CITE),
    "ueqs": ("UEQ-S pragmatic and hedonic quality", "UEQ-S score", (-3, 3), "schrepp2017ueqs"),
    "psi_soc": ("Social Competence subscale of PSI", "PSI Social Competence score", (1, 7),
                "barchard2020psi,barchard2018psimanual"),
}


def format_p(p):
    if pd.isna(p):
        return r"\mathrm{n/a}"
    # APA style: no leading zero, and bounds at the ends of the three-decimal range.
    if p < .001:
        return "<.001"
    if p > .999:
        return ">.999"
    # Three decimals would put a value on .050 even though it is on one side of .05.
    precision = 4 if f"{p:.3f}" == "0.050" and p != .05 else 3
    return f"{p:.{precision}f}".lstrip("0")


def half_up(value, digits=2):
    """Fixed-point text like f"{value:.{digits}f}", but an exact half rounds away from zero."""
    # Decimal(float) is the float's exact value, so only a true half (3.125, not 2.675) changes.
    return str(Decimal(float(value)).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def save_plot(fig, directory, name):
    fig.savefig(directory / f"{name}.pdf", metadata={"CreationDate": None})
    fig.savefig(directory / f"{name}.png", dpi=200)
    plt.close(fig)


def plot_policies(scores, descriptions, pairs, group, directory):
    _, axis_label, (low, high), _ = INSTRUMENTS[group]
    measures = descriptions[["measure", "label"]].drop_duplicates()
    p_values = pairs.set_index(["measure", "first", "second"]).p_holm
    is_subscale = group == "mdmt_subscales"
    fig, ax = plt.subplots(figsize=(PRINT_WIDTH, 3.3 if is_subscale else 3.05))
    fig.subplots_adjust(left=.09, right=.99, bottom=.27, top=.70 if is_subscale else .735)
    centres = np.arange(len(measures))
    offsets = {"A": -.27, "B": 0, "C": .27}
    trans = ax.get_xaxis_transform()
    for centre, measure in zip(centres, measures.measure):
        wide = scores.pivot(index="id", columns="scenario", values=measure)
        for policy, (_, colour) in POLICIES.items():
            ax.boxplot(wide[policy].dropna(), positions=[centre + offsets[policy]], widths=.22,
                       patch_artist=True, manage_ticks=False, whis=1.5,
                       boxprops={"facecolor": colour, "edgecolor": "#253744", "linewidth": .8},
                       medianprops={"color": "#182a35", "linewidth": 1.25},
                       whiskerprops={"color": "#454e53", "linewidth": .75},
                       capprops={"color": "#454e53", "linewidth": .75},
                       flierprops={"marker": "d", "markersize": 2.5, "markerfacecolor": "#566570",
                                   "markeredgecolor": "#354851", "markeredgewidth": .45})
        for layer, (first, second) in enumerate([("B", "A"), ("C", "B"), ("C", "A")]):
            left, right = centre + offsets[second], centre + offsets[first]
            h = 1.025 + layer * .138
            ax.plot([left, left, right, right], [h - .022, h, h, h - .022], transform=trans,
                    color="#343e45", lw=.65, clip_on=False)
            p = p_values.loc[measure, first, second]
            value = format_p(p)
            annotation = f"p {value[0]} {value[1:]}" if value[0] in "<>" else f"p = {value}"
            ax.text((left + right) / 2, h + .010, annotation, transform=trans,
                    ha="center", va="bottom", fontsize=8.6,
                    weight="bold" if pd.notna(p) and p < .05 else "normal")
    if is_subscale:
        ax.axvline(1.5, color="#c4cbd0", lw=.6)
        for centre, label in [(.5, "Performance trust"), (3, "Moral trust")]:
            ax.text(centre, 1.52, label, transform=trans, ha="center", va="center",
                    weight="semibold", fontsize=8.6)
    ax.set_xlim(-.55, len(measures) - .45)
    ax.set_ylim(low - .12, high + .12)
    ax.set_yticks(range(low, high + 1))
    ax.set_ylabel(axis_label)
    ax.set_xticks(centres, ["Social Competence (SOC)"] if group == "psi_soc" else measures.label)
    ax.tick_params(axis="x", length=0, pad=4)
    ax.tick_params(axis="y", length=2.5)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e3e7e8", lw=.55)
    if group == "ueqs":
        ax.axhline(0, color="#59666d", linestyle="--", linewidth=.8)
    handles = [Patch(facecolor=c, edgecolor="#384857", lw=.6, label=lab)
               for lab, c in POLICIES.values()]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(.53, .095), ncol=3,
               handlelength=1.3, handletextpad=.42, columnspacing=1.2,
               frameon=False, fontsize=8.6)
    sizes = descriptions.groupby("policy").n.unique()
    if sizes.map(len).eq(1).all():
        per_policy = sizes.str[0]
        sample = (f"{per_policy.iloc[0]} participants" if per_policy.nunique() == 1
                  else "n = " + ", ".join(map(str, per_policy)) + " (legend order)")
    else:
        sample = "Participants per score vary"
    fig.text(.5, .022, f"{sample}  ·  Brackets: Holm-adjusted p across 30 paired tests;"
             " bold: p < .05",
             ha="center", color="#2f3a40", fontsize=8)
    save_plot(fig, directory, f"fig_{group}")


def plot_agreement(scores, directory):
    items = {"ctl": "Felt in control", "acc": "Found it acceptable", "int": "Would use it"}
    answers = scores.set_index("scenario")[list(items)]
    counts = answers.isin([5, 6, 7]).groupby(level=0).sum().reindex(POLICIES, fill_value=0)
    denominators = answers.groupby(level=0).count().reindex(POLICIES, fill_value=0)
    n = scores.id.nunique()
    complete = denominators.eq(n).all().all()

    fig, axes = plt.subplots(1, 3, sharey=True, figsize=(PRINT_WIDTH, 2.75))
    fig.subplots_adjust(left=.232, right=.965, bottom=.25, top=.70, wspace=.3)
    fig.text(.012, .965, "Agreement with each disclosure policy", va="top",
             fontsize=11.5, weight="bold")
    # Each policy can include a different number of participants, so bars show the share.
    subtitle = "Percentage of included participants who agreed (labels: agreed / included)"
    fig.text(.012, .85, subtitle, va="top", fontsize=8.6)

    rows = np.arange(len(POLICIES))
    colours = [colour for _, colour in POLICIES.values()]
    axes[0].set_yticks(rows, ["\n".join(lines) for lines in POLICY_LINES.values()])
    axes[0].set_ylim(len(rows) - .5, -.5)
    for ax, (item, title) in zip(axes, items.items()):
        values = counts[item].to_numpy(dtype=int)
        answered = denominators[item].to_numpy(dtype=int)
        shares = np.divide(100 * values, answered, out=np.zeros(len(values)), where=answered > 0)
        ax.barh(rows, shares, height=.49, color=colours, zorder=2)
        for y, (share, value, total) in enumerate(zip(shares, values, answered)):
            ax.annotate(f"{value}/{total}", (share, y), xytext=(3, 0), textcoords="offset points",
                        va="center", ha="left", color="#182a35", weight="bold", fontsize=8.6)
        ax.set_title(title, fontsize=9.4, weight="bold", pad=4)
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.tick_params(axis="both", length=0, labelsize=8.4, pad=3)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#dce1e4", linewidth=.65)
        for spine in ax.spines.values():
            spine.set_visible(False)
    note = "Agreement includes “somewhat agree”, “agree” and “strongly agree”."
    if complete:
        note += f"\nThe same {n} participants rated all three policies."
    else:
        note += "\nRatings count when the story’s check was answered correctly."
    fig.text(.012, .03, note, va="bottom", color="#2f3a40", fontsize=8)
    save_plot(fig, directory, "fig_agreement")


def plot_rankings(ranks, directory):
    fig, axes = plt.subplots(2, 1, figsize=(PRINT_WIDTH, 3.8), gridspec_kw={"height_ratios": [3, 4]})
    fig.subplots_adjust(left=.405, right=.985, bottom=.12, top=.915, hspace=.58)
    headings = {"Sensing": "Detecting a bystander", "Handling": "Handling a private reminder"}
    for ax, (group, title) in zip(axes, headings.items()):
        data = ranks[ranks.group.eq(group)]
        counts = data.pivot(index="option", columns="rank", values="count").loc[data.option.unique()]
        left = np.zeros(len(counts), dtype=int)
        for position in counts:
            width = counts[position].to_numpy()
            bars = ax.barh(counts.index, width, left=left, height=.66,
                           color=RANK_COLOURS[position - 1], edgecolor="white", linewidth=.7)
            labels = [str(n) if n else "" for n in width]
            ax.bar_label(bars, labels=labels, label_type="center", fontsize=8.5,
                         color="white" if position in (1, 4) else "#19333b")
            left += width
        ax.set_xlim(0, int(data.n.max()))
        ax.invert_yaxis()
        ax.set_title(title, loc="left", fontsize=10, weight="semibold", pad=4)
        ax.set_xticks([])
        ax.tick_params(axis="y", length=0, labelsize=8.6, pad=4)
        for spine in ax.spines.values():
            spine.set_visible(False)
    handles = [Patch(facecolor=c, label=label) for c, label in
               zip(RANK_COLOURS, ["1st choice", "2nd choice", "3rd choice", "4th choice"])]
    fig.legend(handles=handles, loc="lower center", frameon=False, ncol=4,
               handlelength=1.5, columnspacing=1.6, fontsize=8.6)
    save_plot(fig, directory, "fig_rankings")


def write_tables(descriptions, omnibus, directory):
    lines = ["% Generated by survey/analysis/render_figures.py from the survey exports."]
    for group, (title, _, _, sources) in INSTRUMENTS.items():
        rows = descriptions[descriptions.group.eq(group)]
        tests = omnibus[omnibus.group.eq(group)]
        sizes = rows.n.unique()
        sample = (f"Each policy includes the same {sizes[0]} participants."
                  if len(sizes) == 1 and tests.n.eq(sizes[0]).all() else
                  "A story's ratings are included when its manipulation check was answered correctly. "
                  "The Friedman test uses participants included for all three policies.")
        if group == "mdmt_factors":
            lines.append(r"\clearpage")
        lines.extend([
            r"\begin{center}\begin{minipage}{\linewidth}", r"\captionsetup{type=table}",
            r"\centering\footnotesize",
            rf"\caption[{title} by policy]{{{title} by policy~\cite{{{sources}}}. {sample}}}",
            rf"\label{{tab:study-{group.replace('_', '-')}}}",
            r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrrr@{}}", r"\toprule",
            r"Score and policy & $n$ & Mean & SD & Median & 95\,\% CI of mean & $\alpha$ \\",
            r"\midrule",
        ])
        # Each score heads its own block, so the policy names get the full first column.
        for row in rows.itertuples():
            if row.policy == "A":
                if row.Index != rows.index[0]:
                    lines.append(r"\addlinespace[3pt]")
                lines.append(rf"\multicolumn{{7}}{{@{{}}l}}{{\emph{{{row.label}}}}} \\")
            alpha = rf"${half_up(row.alpha)}$".replace("$0.", "$.") if pd.notna(row.alpha) else "--"
            lines.append(rf"\quad {POLICIES[row.policy][0]} & ${row.n}$ & ${half_up(row.mean)}$ & "
                         rf"${half_up(row.sd)}$ & ${half_up(row.median)}$ & "
                         rf"$[{half_up(row.ci_low)}, {half_up(row.ci_high)}]$ & {alpha} \\")
        lines.extend([
            r"\bottomrule\end{tabular*}", r"\par\medskip",
            r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrr@{}}", r"\toprule",
            r"Score & $n$ & Friedman $\chi^2(2)$ & Raw $p$ & Holm $p$ & Kendall's $W$ \\",
            r"\midrule",
        ])
        for row in tests.itertuples():
            chi = half_up(row.chi2) if pd.notna(row.chi2) else r"\mathrm{n/a}"
            w = half_up(row.kendall_w, 3).lstrip("0") if pd.notna(row.kendall_w) else r"\mathrm{n/a}"
            lines.append(rf"{row.label} & ${row.n}$ & ${chi}$ & ${format_p(row.p_raw)}$ & "
                         rf"${format_p(row.p_holm)}$ & ${w}$ \\")
        lines.extend([r"\bottomrule\end{tabular*}", r"\end{minipage}\end{center}", ""])
    (directory / "study_instruments.tex").write_text("\n".join(lines), encoding="utf-8")


def write_robustness_table(pairs, all_pairs, directory):
    """Paired comparisons in the main analysis beside the same tests on all completers."""
    n_all = int(all_pairs.n.max())
    keys = ["measure", "first", "second"]
    merged = pairs.merge(all_pairs[keys + ["n", "median_difference", "p_holm"]], on=keys,
                         suffixes=("", "_all"))

    def p_cell(p):
        cell = f"${format_p(p)}$"
        return rf"$\mathbf{{{format_p(p)}}}$" if pd.notna(p) and p < .05 else cell

    lines = [
        "% Generated by survey/analysis/render_figures.py from the survey exports.",
        r"\begin{center}\begin{minipage}{\linewidth}", r"\captionsetup{type=table}",
        r"\centering\footnotesize",
        rf"\caption[Paired comparisons with and without the check-based exclusion]{{Paired "
        rf"comparisons with and without the check-based exclusion. The main analysis includes "
        rf"a story's ratings when its manipulation check was answered correctly. The "
        rf"robustness check includes all {n_all} completers. $\tilde{{d}}$ is the median "
        rf"within-person difference in score points, first policy minus second. Holm adjustment is across the 30 tests of "
        rf"each analysis. Bold: $p < .05$.}}",
        r"\label{tab:study-robustness}",
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrrr@{}}", r"\toprule",
        r" & \multicolumn{3}{c}{Main analysis} & \multicolumn{3}{c}{All completers} \\",
        r"\cmidrule(lr){2-4}\cmidrule(l){5-7}",
        r"Score & $n$ & $\tilde{d}$ & Holm $p$ & $n$ & $\tilde{d}$ & Holm $p$ \\",
    ]
    # One block per comparison, headed by the two policy names.
    order = {pair: i for i, pair in enumerate(dict.fromkeys(zip(merged["first"], merged["second"])))}
    merged = merged.assign(block=[order[pair] for pair in zip(merged["first"], merged["second"])])
    merged = merged.sort_values("block", kind="stable")
    previous = None
    for row in merged.itertuples():
        if (row.first, row.second) != previous:
            lines.append(r"\midrule" if previous is None else r"\addlinespace[4pt]")
            first, second = POLICIES[row.first][0], POLICIES[row.second][0].lower()
            lines.append(rf"\multicolumn{{7}}{{@{{}}l}}{{\emph{{{first}}} minus "
                         rf"\emph{{{second}}}}} \\")
            previous = (row.first, row.second)
        lines.append(
            rf"\quad {row.label} & ${row.n}$ & "
            rf"${half_up(row.median_difference)}$ & {p_cell(row.p_holm)} & ${row.n_all}$ & "
            rf"${half_up(row.median_difference_all)}$ & {p_cell(row.p_holm_all)} \\")
    lines.extend([r"\bottomrule\end{tabular*}", r"\end{minipage}\end{center}", ""])
    (directory / "study_robustness.tex").write_text("\n".join(lines), encoding="utf-8")


def render_results(scores, descriptions, omnibus, pairs, rankings, directory, all_pairs=None):
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 8.6,
                         "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#637079", "axes.linewidth": .65,
                         "text.color": "#182a35", "xtick.color": "#273840", "ytick.color": "#273840"}):
        for group in INSTRUMENTS:
            plot_policies(scores, descriptions[descriptions.group.eq(group)], pairs, group, directory)
        plot_agreement(scores, directory)
        plot_rankings(rankings, directory)
    write_tables(descriptions, omnibus, directory)
    if all_pairs is not None:
        write_robustness_table(pairs, all_pairs, directory)


def publish_to_thesis(directory, thesis):
    if not (thesis / "main.tex").is_file():
        raise ValueError(f"{thesis} does not contain the thesis main.tex")
    images = thesis / "images" / "study"
    tables = thesis / "tables"
    images.mkdir(parents=True, exist_ok=True)
    tables.mkdir(exist_ok=True)
    for name in [*INSTRUMENTS, "agreement", "rankings"]:
        shutil.copyfile(directory / f"fig_{name}.pdf", images / f"fig_{name}.pdf")
    for name in ["study_instruments.tex", "study_robustness.tex"]:
        shutil.copyfile(directory / name, tables / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thesis-dir", type=Path, help="Copy the study figure PDFs and editable tables into this LaTeX project")
    args = parser.parse_args()
    stems = ["long_scores", "measure_descriptives", "policy_omnibus", "policy_pairs", "ranking_counts"]
    inputs = [pd.read_csv(OUT / f"{stem}.csv", float_precision="round_trip") for stem in stems]
    all_pairs = pd.read_csv(OUT / "policy_pairs_all_completers.csv", float_precision="round_trip")
    render_results(*inputs, OUT, all_pairs)
    if args.thesis_dir:
        publish_to_thesis(OUT, args.thesis_dir)
