"""Build the oral presentation script from Markdown and saved figures."""

from argparse import ArgumentParser
from dataclasses import replace
from pathlib import Path
from re import Match, sub
from string import Template
from tempfile import TemporaryDirectory

from pm25.baselines import read_baseline
from pm25.config import ProjectConfig, load_config
from pm25.data_checks import read_summary
from pm25.features import read_features
from pm25.holdout import read_holdout
from pm25.preprocessing import read_preprocessing
from pm25.report import (
    format_feature_coverage, format_holdout_comparison, format_preprocessing_blocks,
    format_validation_blocks, format_validation_comparison,
)
from pm25.report_details import (
    bounds_table, format_ablation, format_group_rows, image, load_report_analysis, number, residual_evidence,
    profile_evidence, search_evidence, training_validation_evidence,
)
from pm25.report_evidence import table
from pm25.report_evidence import (
    development_evidence, interval_rows, period_shift_rows, prediction_evidence, quality_evidence, uncertainty_evidence,
)
from pm25.report_layout import write_report_pdf
from pm25.targets import read_targets


def presentation_evidence(config: ProjectConfig) -> dict[str, str]:
    """Prepare the tables and examples that accompany the oral explanations."""
    forecast = {"horizon_hours": config.horizon_hours, "test_start": config.test_start}
    folds = {**forecast, "validation_starts": config.validation_starts}
    quality = read_summary(config.quality_summary, test_start=config.test_start)
    targets = read_targets(config.target_summary, **forecast)
    baseline = read_baseline(config.persistence_summary, **folds)
    features = read_features(config.feature_summary, **forecast, pm25_lags=config.pm25_lags)
    preprocessing = read_preprocessing(config.preprocessing_summary, **folds, pm25_lags=config.pm25_lags)
    holdout = read_holdout(config)
    profile, diagnostics, sensitivity, search, residuals = load_report_analysis(config, holdout)
    ridge = sensitivity["ridge"][str(config.ridge_alpha)]
    boosting = sensitivity["boosting"][str(config.boosting.max_leaf_nodes)]
    development = targets["development"]
    return {
        **quality_evidence(quality),
        **training_validation_evidence(ridge, boosting),
        **profile_evidence(profile),
        **search_evidence(search),
        **residual_evidence(residuals, diagnostics),
        "period_shift_rows": period_shift_rows(config, baseline, holdout, diagnostics["thresholds"]["p90"]),
        "interval_rows": interval_rows(config, holdout),
        "evidence_target_counts": table(("Esito dell'allineamento", "Casi"), [
            ("Candidati nello sviluppo", number(development["candidates"])),
            ("Misura futura disponibile", number(development["available"])),
            ("Riga presente e misura mancante", number(development["missing_value"])),
            ("Riga futura assente", number(development["missing_row"])),
            ("Emissioni prima del confine con target nel test", number(targets["origins_crossing_cutoff"])),
            ("Emissioni con target oltre il calendario", number(targets["outside_calendar"])),
        ]),
        "evidence_development_record": development_evidence(config, quality),
        "evidence_baseline_rows": format_validation_blocks(baseline),
        "evidence_input_rows": format_feature_coverage(features),
        "evidence_preprocessing_rows": format_preprocessing_blocks(preprocessing),
        "evidence_validation_rows": format_validation_comparison(ridge, boosting),
        "evidence_ablation_rows": format_ablation(ridge, boosting, sensitivity),
        "evidence_bounds_rows": bounds_table(sensitivity["nonnegative_predictions"]),
        "evidence_test_rows": format_holdout_comparison(holdout),
        "evidence_test_record": prediction_evidence(config.analysis_dir / "holdout_predictions.csv.gz"),
        "evidence_band_rows": format_group_rows(diagnostics["groups"]["band"]),
        "evidence_uncertainty": uncertainty_evidence(config, holdout),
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
        width = 390 if path.stem == "feature_correlations" else width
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
