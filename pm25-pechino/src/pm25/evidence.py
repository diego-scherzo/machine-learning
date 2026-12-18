"""Collect the output blocks shared by the reports and the oral script, in the order of the analysis."""

from contextlib import redirect_stdout
from io import StringIO

from pm25.config import ProjectConfig
from pm25.console_output import (
    console_block, diagnosis_lines, exploration_headline, feature_headline, print_baseline, print_feature_summary,
    print_holdout, print_preprocessing, print_validation, profile_sections, target_lines,
)
from pm25.alert_levels import level_lines, read_alert_levels
from pm25.alerts import LABELS, alert_lines, read_alerts, sweep_lines
from pm25.components import component_lines, read_components
from pm25.importance import importance_lines, read_importance
from pm25.knn import neighbor_lines
from pm25.logistic import logistic_lines, read_logistic
from pm25.report_evidence import (
    development_evidence, followup_evidence, missing_target_evidence, prediction_evidence, quality_evidence,
)
from pm25.results import SavedResults

PROFILE_LABELS = {
    "stations": "PM2.5 per stazione", "wind": "Direzione del vento", "bivariate": "Casi dei grafici a densità",
    "autocorrelation": "Autocorrelazione del PM2.5", "correlations": "Correlazioni tra le feature",
    "extremes": "Valori estremi", "target": "Target e sbilanciamento",
    "conditions": "Meteo all’emissione e superamenti",
}


def printed_lines(show, summary) -> list[str]:
    """Capture what a command prints, so the documents show the same output as the terminal."""
    buffer = StringIO()
    with redirect_stdout(buffer):
        show(summary)
    return buffer.getvalue().strip("\n").split("\n")


def input_component_lines(preprocessing: dict) -> list[str]:
    """Show the variance of the other stations kept by the model inputs in each validation block."""
    lines = [f"{'Validation from':<17}{'Lowest':>9}{'Highest':>9}"]
    for fold in preprocessing["folds"]:
        low, high = fold["component_variance"]
        lines.append(f"{fold['start']:<17}{low:>9.1%}{high:>9.1%}")
    return lines


def input_component_range(preprocessing: dict) -> dict[str, str]:
    shares = [share for fold in preprocessing["folds"] for share in fold["component_variance"]]
    return {
        key: f"{100 * value:.1f}%".replace(".", ",")
        for key, value in (("input_variance_low", min(shares)), ("input_variance_high", max(shares)))
    }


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
        "evidence_components": console_block(
            "Componenti principali delle stazioni (pm25 analyze-components)", component_lines(read_components(config))
        ),
        "evidence_preprocessing": printed(
            "Controllo del preprocessing (pm25 audit-preprocessing)", print_preprocessing, results.preprocessing
        ),
        "evidence_input_components": console_block(
            "Componenti in ingresso (pm25 audit-preprocessing)", input_component_lines(results.preprocessing)
        ),
        **input_component_range(results.preprocessing),
        "evidence_ridge_validation": printed(
            "Ridge in validazione (pm25 evaluate-ridge)", print_validation, results.ridge
        ),
        "evidence_forest_validation": printed(
            "Random Forest in validazione (pm25 evaluate-forest)", print_validation, results.forest
        ),
        "evidence_boosting_validation": printed(
            "Boosting in validazione (pm25 evaluate-boosting)", print_validation, results.boosting
        ),
        "evidence_knn_validation": printed(
            "k-NN pesato in validazione (pm25 evaluate-knn)", print_validation, results.knn
        ),
        "evidence_knn_search": console_block("Numero di vicini (pm25 evaluate-knn)", neighbor_lines(results.knn)),
        "evidence_logistic": console_block(
            "Regressione logistica in validazione (pm25 evaluate-logistic)", logistic_lines(read_logistic(config))
        ),
        "evidence_alert_levels": console_block(
            "Livelli di segnalazione in validazione (pm25 select-alert-levels)",
            level_lines(read_alert_levels(config), LABELS),
        ),
        "evidence_importance": console_block(
            "Importanza per permutazione (pm25 analyze-importance)", importance_lines(read_importance(config))
        ),
        "evidence_holdout": printed("Test finale (pm25 evaluate-test)", print_holdout, results.holdout),
        "evidence_test_record": prediction_evidence(config.analysis_dir / "holdout_predictions.csv.gz"),
        "evidence_diagnose": console_block("Diagnostica del test (pm25 diagnose-test)", diagnosis_lines(diagnostics)),
        "evidence_alerts": console_block(
            "Segnalazioni simulate sul test (pm25 diagnose-alerts)", alert_lines(read_alerts(config, results.holdout))
        ),
        "evidence_alert_sweep": console_block(
            "Soglie e intervalli delle segnalazioni simulate (pm25 diagnose-alerts)", sweep_lines(read_alerts(config, results.holdout))
        ),
        **missing_target_evidence(diagnostics),
        **followup_evidence(profile, diagnostics, residuals, results.holdout),
    }
