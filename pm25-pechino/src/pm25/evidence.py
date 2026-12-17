"""Collect the output blocks shared by the reports and the oral script, in the order of the analysis."""

from contextlib import redirect_stdout
from io import StringIO

from pm25.config import ProjectConfig
from pm25.console_output import (
    console_block, diagnosis_lines, exploration_headline, feature_headline, print_baseline, print_feature_summary,
    print_holdout, print_preprocessing, print_validation, profile_sections, target_lines,
)
from pm25.importance import importance_lines, read_importance
from pm25.report_evidence import (
    development_evidence, followup_evidence, missing_target_evidence, prediction_evidence, quality_evidence,
)
from pm25.results import SavedResults

PROFILE_LABELS = {
    "stations": "PM2.5 per stazione", "wind": "Direzione del vento", "bivariate": "Casi dei grafici a densità",
    "autocorrelation": "Autocorrelazione del PM2.5", "correlations": "Correlazioni tra le feature",
    "extremes": "Valori estremi", "cardinality": "Valori distinti",
}


def printed_lines(show, summary) -> list[str]:
    """Capture what a command prints, so the documents show the same output as the terminal."""
    buffer = StringIO()
    with redirect_stdout(buffer):
        show(summary)
    return buffer.getvalue().strip("\n").split("\n")


def output_blocks(
    config: ProjectConfig, results: SavedResults, profile: dict, diagnostics: dict, residuals: dict,
) -> dict[str, str]:
    """Return every printed block and extract that the documents can quote."""

    def printed(label: str, show, summary) -> str:
        return console_block(label, printed_lines(show, summary))

    return {
        **quality_evidence(results.quality),
        "evidence_targets": console_block("Allineamento dei target (pm25 build-targets)", target_lines(results.targets)),
        "evidence_exploration": console_block(
            "PM2.5 di sviluppo (pm25 explore-data)", exploration_headline(results.exploration)
        ),
        "evidence_baseline": printed("Persistenza (pm25 evaluate-persistence)", print_baseline, results.baseline),
        "evidence_features": console_block(
            "Ingressi condivisi (pm25 build-features)", feature_headline(results.features)
        ),
        "evidence_feature_summary": printed(
            "Ingressi e mancanti (pm25 build-features)", print_feature_summary, results.features
        ),
        "evidence_development_record": development_evidence(config, results.quality),
        **{
            f"evidence_{key}": console_block(f"{PROFILE_LABELS[key]} (pm25 analyze-data)", lines)
            for key, lines in profile_sections(profile).items()
        },
        "evidence_preprocessing": printed(
            "Controllo del preprocessing (pm25 audit-preprocessing)", print_preprocessing, results.preprocessing
        ),
        "evidence_ridge_validation": printed(
            "Ridge in validazione (pm25 evaluate-ridge)", print_validation, results.ridge
        ),
        "evidence_forest_validation": printed(
            "Random Forest in validazione (pm25 evaluate-forest)", print_validation, results.forest
        ),
        "evidence_boosting_validation": printed(
            "Boosting in validazione (pm25 evaluate-boosting)", print_validation, results.boosting
        ),
        "evidence_importance": console_block(
            "Importanza per permutazione (pm25 analyze-importance)", importance_lines(read_importance(config))
        ),
        "evidence_holdout": printed("Test finale (pm25 evaluate-test)", print_holdout, results.holdout),
        "evidence_test_record": prediction_evidence(config.analysis_dir / "holdout_predictions.csv.gz"),
        "evidence_diagnose": console_block("Diagnostica del test (pm25 diagnose-test)", diagnosis_lines(diagnostics)),
        **missing_target_evidence(diagnostics),
        **followup_evidence(profile, diagnostics, residuals, results.holdout),
    }
