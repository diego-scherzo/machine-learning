"""Build the oral presentation script from Markdown and saved figures."""

from argparse import ArgumentParser
from contextlib import redirect_stdout
from io import StringIO
from dataclasses import replace
from pathlib import Path
from re import Match, sub
from string import Template
from tempfile import TemporaryDirectory

from pm25.baselines import read_baseline
from pm25.config import ProjectConfig, load_config
from pm25.console_output import exploration_headline, feature_headline, profile_sections, target_lines
from pm25.data_checks import format_development_missing, format_missing_runs, format_split, read_summary
from pm25.exploration import read_exploration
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
from pm25.report_evidence import console_block, table
from pm25.report_evidence import (
    development_evidence, followup_evidence, interval_rows, missing_target_evidence, period_shift_rows, prediction_evidence, quality_evidence, uncertainty_evidence,
)
from pm25.report_layout import write_report_pdf
from pm25.targets import read_targets


def printed_lines(show, summary) -> list[str]:
    """Capture what a command prints, so the script shows the same output as the terminal."""
    from pm25.__main__ import print_baseline, print_feature_summary, print_holdout, print_preprocessing, print_validation  # noqa: F401

    buffer = StringIO()
    with redirect_stdout(buffer):
        show(summary)
    return buffer.getvalue().strip("\n").split("\n")


def presentation_evidence(config: ProjectConfig) -> dict[str, str]:
    """Prepare the tables and examples that accompany the oral explanations."""
    from pm25.__main__ import print_baseline, print_feature_summary, print_holdout, print_preprocessing, print_validation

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
    exploration = read_exploration(config.exploration_summary, test_start=config.test_start)
    profile_labels = {
        "cardinality": "Valori distinti", "autocorrelation": "Autocorrelazione del PM2.5",
        "correlations": "Correlazioni tra le feature", "extremes": "Valori estremi", "stations": "PM2.5 per stazione",
        "wind": "Direzione del vento", "bivariate": "Casi dei grafici a densità",
    }
    return {
        "evidence_split": console_block("Divisione cronologica (pm25 inspect-data)", format_split(quality)),
        "evidence_dev_missing": console_block("Mancanti nello sviluppo (pm25 inspect-data)", format_development_missing(quality)),
        "evidence_runs": console_block("Sequenze di ore mancanti (pm25 inspect-data)", format_missing_runs(quality)),
        "evidence_exploration": console_block("PM2.5 di sviluppo (pm25 explore-data)", exploration_headline(exploration)),
        "evidence_targets": console_block("Allineamento dei target (pm25 build-targets)", target_lines(targets)),
        "evidence_features": console_block("Ingressi condivisi (pm25 build-features)", feature_headline(features)),
        **{
            f"evidence_{key}": console_block(f"{profile_labels[key]} (pm25 analyze-data)", lines)
            for key, lines in profile_sections(profile).items()
        },
        **quality_evidence(quality),
        **training_validation_evidence(ridge, boosting),
        **profile_evidence(profile),
        **missing_target_evidence(config),
        **followup_evidence(config),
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
        "evidence_baseline": console_block("Persistenza (pm25 evaluate-persistence)", printed_lines(print_baseline, baseline)),
        "evidence_feature_summary": console_block(
            "Ingressi e mancanti (pm25 build-features)", printed_lines(print_feature_summary, features)
        ),
        "evidence_preprocessing": console_block(
            "Controllo del preprocessing (pm25 audit-preprocessing)", printed_lines(print_preprocessing, preprocessing)
        ),
        "evidence_ridge_validation": console_block("Ridge in validazione (pm25 evaluate-ridge)", printed_lines(print_validation, ridge)),
        "evidence_boosting_validation": console_block(
            "Boosting in validazione (pm25 evaluate-boosting)", printed_lines(print_validation, boosting)
        ),
        "evidence_diagnose": console_block("Diagnostica del test (pm25 diagnose-test)", [
            f"Scored {diagnostics['observed_targets']} targets and {diagnostics['common_rows']} common cases.",
            *[f"{model}: {scores['negative']} negative predictions among scored targets."
              for model, scores in diagnostics["overall"].items()],
        ]),
        "evidence_holdout": console_block("Test finale (pm25 evaluate-test)", printed_lines(print_holdout, holdout)),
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
