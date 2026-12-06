"""The ingest report's sections on what is in the matrices: small RNAs and column sums."""

from collections import Counter

from .ingest import Cohort, Ingest, Matrix, pre_treatment
from .manifest import SmallRnaFilter
from .markdown import table
from .scaling import TopFeature, spread


def family_lines(result: Ingest, rule: SmallRnaFilter) -> list[str]:
    cohorts = (result.train, result.transfer)
    found = [Counter(rule.family_of(c.genes.final[name]) for name in c.small_rna) for c in cohorts]
    rows: list[list[object]] = []
    for member in rule.families:
        named = [f"{prefix}*" for prefix in member.prefixes] + list(member.symbols)
        rows.append([member.family, ", ".join(named), *(n[member.family] for n in found)])
    rows.append(["all", "", *(len(c.small_rna) for c in cohorts)])
    header = ["Family", "Symbols", *(f"Removed, {c.accession}" for c in cohorts)]
    return table(header, rows)


def filter_lines(result: Ingest) -> list[str]:
    rule = result.small_rna_filter
    if rule is None:
        return ["## Small RNA filter", "", "OFF for this run: every feature is kept.", ""]
    rows: list[list[object]] = []
    for cohort in (result.train, result.transfer):
        for matrix in cohort.matrices.values():
            shares = pre_treatment(matrix, matrix.removed_share).values()
            row = [cohort.accession, matrix.kind, cohort.features, len(cohort.small_rna)]
            rows.append([*row, f"{min(shares):.1%} to {max(shares):.1%}"])
    header = ["Cohort", "Matrix", "Features", "Removed", "Share of a pre-treatment sample"]
    return [
        "## Small RNA filter",
        "",
        f"The rule: remove {rule.rule}. FPKM divides by transcript length, so a few reads "
        "on a very short transcript can become a very large value. The same rule is applied "
        "to every matrix of both cohorts. It was chosen from measurements that use no "
        "response labels, and the list is frozen.",
        "",
        "Families and the symbols that identify them, from the manifest. Symbols ending "
        f"{', '.join(rule.kept_suffixes)} are kept despite a matching start: they are long "
        "host genes.",
        "",
        *family_lines(result, rule),
        *table(header, rows),
    ]


def top_lines(title: str, top: list[TopFeature]) -> list[str]:
    rows: list[list[object]] = [
        [t.feature, t.symbol, f"{t.max_share:.1%}", t.sample, f"{t.median_share:.1%}"] for t in top
    ]
    header = ["Feature", "Symbol", "Largest share of a sample", "In sample", "Median share"]
    return [title, "", *table(header, rows)]


def sum_note(cohort: Cohort, matrix: Matrix) -> list[str]:
    file_sums = spread(pre_treatment(matrix, matrix.file_sums))
    lines = [
        f"### {cohort.accession} {matrix.kind}",
        "",
        f"Column sum max/min over pre-treatment samples: {file_sums:.2f} in the file, "
        f"{spread(matrix.kept_sums):.2f} after the filter.",
    ]
    if matrix.kind == "fpkm":
        file_q = spread(pre_treatment(matrix, matrix.file_quartiles))
        lines.append(
            f"Upper quartile of expressed features, max/min: {file_q:.2f} in the file, "
            f"{spread(matrix.kept_quartiles):.2f} after the filter. Not applied: rescaling "
            f"each sample to the median file total would give "
            f"{spread(matrix.rescaled_quartiles):.2f}."
        )
    return [
        *lines,
        "",
        *top_lines("Largest shares of any one sample's total, as in the file:", matrix.file_top),
        *top_lines("The same after the filter:", matrix.kept_top),
    ]


def per_sample_lines(cohort: Cohort, matrix: Matrix) -> list[str]:
    rows: list[list[object]] = []
    for sample in cohort.samples:
        name = sample.sample
        kept = f"{matrix.kept_sums[name]:.0f}" if name in matrix.kept_sums else "dropped"
        row = [name, sample.patient, sample.visit, sample.outcome.replace("_", " ")]
        share = f"{matrix.removed_share[name]:.1%}"
        rows.append([*row, f"{matrix.file_sums[name]:.0f}", share, kept])
    header = ["Sample", "Patient", "Visit", "Outcome", "Column sum in file"]
    return [
        f"### {cohort.accession} {matrix.kind}, every sample",
        "",
        *table([*header, "Removed by filter", "Column sum after"], rows),
    ]


def matrix_lines(result: Ingest) -> list[str]:
    cohorts = (result.train, result.transfer)
    pairs = [(cohort, matrix) for cohort in cohorts for matrix in cohort.matrices.values()]
    lines = [
        *filter_lines(result),
        "## Column sums",
        "",
        "No sample is rescaled. In GSE78220 the totals differ because of a few very large "
        "features while typical genes mostly do not, so dividing by the total would move "
        "samples apart. See the worked example in the README.",
        "",
    ]
    for cohort, matrix in pairs:
        lines += sum_note(cohort, matrix)
    for cohort, matrix in pairs:
        lines += per_sample_lines(cohort, matrix)
    return lines
