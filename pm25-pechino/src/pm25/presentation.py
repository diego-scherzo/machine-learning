"""Build the oral presentation script from Markdown and saved figures."""

from argparse import ArgumentParser
from dataclasses import replace
from pathlib import Path
from re import Match, sub
from string import Template
from tempfile import TemporaryDirectory

from pm25.config import ProjectConfig, load_config
from pm25.evidence import output_blocks
from pm25.report_details import (
    bounds_table, format_ablation, image, load_report_analysis, profile_evidence, residual_evidence, search_evidence,
    training_validation_evidence,
)
from pm25.report_evidence import interval_rows, period_shift_rows
from pm25.report_layout import write_report_pdf
from pm25.results import read_results


def presentation_evidence(config: ProjectConfig) -> dict[str, str]:
    """Prepare the output blocks, tables and figures quoted by the oral explanations."""
    results = read_results(config)
    profile, diagnostics, sensitivity, search, residuals = load_report_analysis(config, results.holdout)
    ridge = sensitivity["ridge"][str(config.ridge_alpha)]
    boosting = sensitivity["boosting"][str(config.boosting.max_leaf_nodes)]
    return {
        **output_blocks(config, results, profile, diagnostics, residuals),
        **profile_evidence(profile),
        **training_validation_evidence(results.ridge, results.forest, results.boosting),
        "forest_trees": str(results.forest["parameters"]["n_estimators"]),
        "forest_leaf_rows": str(results.forest["parameters"]["min_samples_leaf"]),
        "evidence_ablation_rows": format_ablation(ridge, results.forest, boosting, sensitivity),
        "evidence_bounds_rows": bounds_table(sensitivity["nonnegative_predictions"]),
        **search_evidence(search),
        "interval_rows": interval_rows(config, results.holdout),
        "period_shift_rows": period_shift_rows(
            config, results.baseline, results.holdout, diagnostics["thresholds"]["p90"]
        ),
        **residual_evidence(residuals, diagnostics),
    }


def build_presentation(config_path: Path) -> Path:
    config = load_config(config_path)
    report = config.report
    directory = report.source.parent
    source = directory / "discorso.md"
    destination = directory / "discorso.pdf"
    cover = report.cover
    if cover is not None:
        cover = replace(cover, document_type="Copione per la discussione orale")

    def embed_figure(match: Match[str]) -> str:
        alt, relative_path = match.groups()
        path = source.parent / relative_path
        width = 365 if path.stem in {"development_histograms", "station_correlations"} else 430
        width = 390 if path.stem in {"feature_correlations", "permutation_importance"} else width
        return image({path.stem: path.read_bytes()}, path.stem, alt, width=width)

    source_text = Template(source.read_text(encoding="utf-8")).substitute(presentation_evidence(config))
    markdown = sub(
        r"(?m)^!\[([^\]\n]+)\]\(([^)\n]+\.png)\)[ \t]*$",
        embed_figure,
        source_text,
    )
    with TemporaryDirectory(dir=directory) as staging:
        staged = Path(staging) / destination.name
        write_report_pdf(
            markdown, staged, cover=cover, font_dir=report.font_dir,
            extended=False, separate_chapters=True, prose_size=13, prose_line_height=1.38,
            numbered_subsections=True,
        )
        staged.replace(destination)
    return destination


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config.toml"))
    args = parser.parse_args()
    print(f"Presentation written to {build_presentation(args.config)}")


if __name__ == "__main__":
    main()
