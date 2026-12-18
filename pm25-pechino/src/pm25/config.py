"""Load settings for the forecast experiment and its report."""

import tomllib
from dataclasses import dataclass
from datetime import date
from math import isfinite
from pathlib import Path


@dataclass(frozen=True, slots=True)
class CoverConfig:
    logo: Path
    university: str
    document_type: str
    title: str
    course: str
    academic_year: str
    authors: tuple[str, ...]
    subtitle: str = ""


@dataclass(frozen=True, slots=True)
class ReportConfig:
    source: Path
    output: Path
    font_dir: Path | None
    cover: CoverConfig | None
    compact_source: Path | None = None


@dataclass(frozen=True, slots=True)
class ForestConfig:
    n_estimators: int
    max_features: float
    min_samples_leaf: int
    random_state: int


@dataclass(frozen=True, slots=True)
class KnnConfig:
    n_neighbors: int


@dataclass(frozen=True, slots=True)
class BoostingConfig:
    max_iter: int
    learning_rate: float
    max_leaf_nodes: int
    random_state: int


@dataclass(frozen=True, slots=True)
class BootstrapConfig:
    block_days: int
    sensitivity_days: tuple[int, ...]
    replicates: int
    confidence_level: float
    random_state: int


@dataclass(frozen=True, slots=True)
class ProjectConfig:
    raw_dir: Path
    quality_summary: Path
    exploration_summary: Path
    target_summary: Path
    feature_summary: Path
    pm25_lags: tuple[int, ...]
    horizon_hours: int
    test_start: date
    validation_starts: tuple[date, ...]
    persistence_summary: Path
    preprocessing_summary: Path
    ridge_alpha: float
    ridge_summary: Path
    forest: ForestConfig
    forest_summary: Path
    boosting: BoostingConfig
    boosting_summary: Path
    knn: KnnConfig
    knn_summary: Path
    holdout_summary: Path
    bootstrap: BootstrapConfig
    uncertainty_summary: Path
    primary_metric: str
    report: ReportConfig

    @property
    def analysis_dir(self) -> Path:
        return self.exploration_summary.parent / "analysis"


def load_config(path: Path) -> ProjectConfig:
    """Resolve project paths relative to the TOML file."""
    with path.open("rb") as config_file:
        settings = tomllib.load(config_file)

    root = path.resolve().parent
    try:
        data = settings["data"]
        raw_dir = root / data["raw_dir"]
        quality_summary = root / data.get("quality_summary", "outputs/data_quality.json")
        exploration_summary = root / data.get("exploration_summary", "outputs/pm25_exploration.json")
        forecast = settings["forecast"]
        horizon_hours = forecast["horizon_hours"]
        target_summary = root / forecast.get("target_summary", "outputs/development_targets.json")
        feature_summary = root / forecast.get("feature_summary", "outputs/development_features.json")
        pm25_lags = forecast.get("pm25_lags", [0, 1, 6, 24])
        evaluation = settings["evaluation"]
        test_start = evaluation["test_start"]
        primary_metric = evaluation["primary_metric"]
        validation_starts = evaluation.get("validation_starts", [])
        persistence_summary = root / evaluation.get("persistence_summary", "outputs/persistence_baseline.json")
        preprocessing_summary = root / evaluation.get("preprocessing_summary", "outputs/preprocessing_audit.json")
        ridge_alpha = evaluation.get("ridge_alpha", 1.0)
        ridge_summary = root / evaluation.get("ridge_summary", "outputs/ridge_validation.json")
        forest_settings = evaluation.get("forest", {})
        if not isinstance(forest_settings, dict):
            raise ValueError("evaluation.forest must be a table.")
        forest = ForestConfig(
            n_estimators=forest_settings.get("n_estimators", 100),
            max_features=forest_settings.get("max_features", 1 / 3),
            min_samples_leaf=forest_settings.get("min_samples_leaf", 20),
            random_state=forest_settings.get("random_state", 42),
        )
        forest_summary = root / forest_settings.get("summary", "outputs/forest_validation.json")
        boosting_settings = evaluation.get("boosting", {})
        if not isinstance(boosting_settings, dict):
            raise ValueError("evaluation.boosting must be a table.")
        boosting = BoostingConfig(
            max_iter=boosting_settings.get("max_iter", 100),
            learning_rate=boosting_settings.get("learning_rate", 0.1),
            max_leaf_nodes=boosting_settings.get("max_leaf_nodes", 31),
            random_state=boosting_settings.get("random_state", 42),
        )
        boosting_summary = root / boosting_settings.get("summary", "outputs/boosting_validation.json")
        knn_settings = evaluation.get("knn", {})
        if not isinstance(knn_settings, dict):
            raise ValueError("evaluation.knn must be a table.")
        knn = KnnConfig(n_neighbors=knn_settings.get("n_neighbors", 100))
        knn_summary = root / knn_settings.get("summary", "outputs/knn_validation.json")
        holdout_summary = root / evaluation.get("holdout_summary", "outputs/holdout_evaluation.json")
        bootstrap_settings = evaluation.get("bootstrap", {})
        if not isinstance(bootstrap_settings, dict):
            raise ValueError("evaluation.bootstrap must be a table.")
        sensitivity_days = bootstrap_settings.get("sensitivity_days", [3, 14])
        if not isinstance(sensitivity_days, list):
            raise ValueError("evaluation.bootstrap.sensitivity_days must be a list.")
        bootstrap = BootstrapConfig(
            block_days=bootstrap_settings.get("block_days", 7),
            sensitivity_days=tuple(sensitivity_days),
            replicates=bootstrap_settings.get("replicates", 10000),
            confidence_level=bootstrap_settings.get("confidence_level", 0.95),
            random_state=bootstrap_settings.get("random_state", 42),
        )
        uncertainty_summary = root / bootstrap_settings.get("summary", "outputs/holdout_uncertainty.json")
        report = settings["report"]
        report_source = root / report["source"]
        compact_source = root / report["compact_source"] if "compact_source" in report else None
        report_output = root / report["output"]
        font_dir = root / report["font_dir"] if "font_dir" in report else None
        cover = None
        if "cover" in report:
            fields = report["cover"]
            text = {
                key: fields[key]
                for key in ("university", "document_type", "title", "course", "academic_year")
            }
            if not all(isinstance(value, str) and value.strip() for value in text.values()):
                raise ValueError("Report cover text must consist of non-empty strings.")
            authors = fields.get("authors", [])
            if not isinstance(authors, list) or not all(
                isinstance(name, str) and name.strip() for name in authors
            ):
                raise ValueError("report.cover.authors must be a list of non-empty strings.")
            subtitle = fields.get("subtitle", "")
            if not isinstance(subtitle, str):
                raise ValueError("report.cover.subtitle must be a string.")
            cover = CoverConfig(logo=root / fields["logo"], authors=tuple(authors), subtitle=subtitle, **text)
    except (KeyError, TypeError) as error:
        raise ValueError(f"Invalid or missing setting in {path}. {error}") from error

    if type(horizon_hours) is not int or horizon_hours < 1:
        raise ValueError("forecast.horizon_hours must be a positive integer.")
    if (
        not isinstance(pm25_lags, list) or not pm25_lags
        or any(type(lag) is not int for lag in pm25_lags)
        or pm25_lags[0] != 0 or sorted(set(pm25_lags)) != pm25_lags
    ):
        raise ValueError("forecast.pm25_lags must be an increasing list of integer hours starting at zero.")
    if type(test_start) is not date:
        raise ValueError("evaluation.test_start must be an unquoted TOML date.")
    if not isinstance(validation_starts, list) or any(type(start) is not date for start in validation_starts):
        raise ValueError("evaluation.validation_starts must be a list of unquoted TOML dates.")
    if not isinstance(primary_metric, str) or not primary_metric.strip():
        raise ValueError("evaluation.primary_metric must be a non-empty string.")
    if type(ridge_alpha) not in (int, float) or not isfinite(ridge_alpha) or ridge_alpha <= 0:
        raise ValueError("evaluation.ridge_alpha must be a finite positive number.")
    if type(forest.n_estimators) is not int or forest.n_estimators < 1:
        raise ValueError("evaluation.forest.n_estimators must be a positive integer.")
    if type(forest.max_features) not in (int, float) or not 0 < forest.max_features <= 1:
        raise ValueError("evaluation.forest.max_features must be a share above zero and at most one.")
    if type(forest.min_samples_leaf) is not int or forest.min_samples_leaf < 1:
        raise ValueError("evaluation.forest.min_samples_leaf must be a positive integer.")
    if type(forest.random_state) is not int or not 0 <= forest.random_state < 2**32:
        raise ValueError("evaluation.forest.random_state must be an unsigned 32-bit integer.")
    if type(boosting.max_iter) is not int or boosting.max_iter < 1:
        raise ValueError("evaluation.boosting.max_iter must be a positive integer.")
    if (
        type(boosting.learning_rate) not in (int, float)
        or not isfinite(boosting.learning_rate) or boosting.learning_rate <= 0
    ):
        raise ValueError("evaluation.boosting.learning_rate must be a finite positive number.")
    if type(boosting.max_leaf_nodes) is not int or boosting.max_leaf_nodes < 2:
        raise ValueError("evaluation.boosting.max_leaf_nodes must be an integer of at least two.")
    if type(boosting.random_state) is not int or not 0 <= boosting.random_state < 2**32:
        raise ValueError("evaluation.boosting.random_state must be an unsigned 32-bit integer.")
    if type(knn.n_neighbors) is not int or knn.n_neighbors < 1:
        raise ValueError("evaluation.knn.n_neighbors must be a positive integer.")
    if knn_summary.suffix.lower() != ".json" or knn_summary.resolve() in {
        ridge_summary.resolve(), forest_summary.resolve(), boosting_summary.resolve(), holdout_summary.resolve(),
    }:
        raise ValueError("evaluation.knn.summary must be a separate JSON file.")
    block_lengths = (bootstrap.block_days, *bootstrap.sensitivity_days)
    if any(type(days) is not int or days < 1 for days in block_lengths) or len(set(block_lengths)) != len(block_lengths):
        raise ValueError("Bootstrap block lengths must be distinct positive numbers of days.")
    if type(bootstrap.replicates) is not int or bootstrap.replicates < 2:
        raise ValueError("evaluation.bootstrap.replicates must be an integer of at least two.")
    if (
        type(bootstrap.confidence_level) not in (int, float)
        or not 0 < bootstrap.confidence_level < 1
    ):
        raise ValueError("evaluation.bootstrap.confidence_level must be between zero and one.")
    if type(bootstrap.random_state) is not int or not 0 <= bootstrap.random_state < 2**32:
        raise ValueError("evaluation.bootstrap.random_state must be an unsigned 32-bit integer.")
    if quality_summary.suffix.lower() != ".json":
        raise ValueError("data.quality_summary must be a JSON file.")
    if exploration_summary.suffix.lower() != ".json" or exploration_summary.resolve() == quality_summary.resolve():
        raise ValueError("data.exploration_summary must be a separate JSON file.")
    if target_summary.suffix.lower() != ".json" or target_summary.resolve() in {
        quality_summary.resolve(), exploration_summary.resolve(),
    }:
        raise ValueError("forecast.target_summary must be a separate JSON file.")
    if persistence_summary.suffix.lower() != ".json" or persistence_summary.resolve() in {
        quality_summary.resolve(), exploration_summary.resolve(), target_summary.resolve(),
    }:
        raise ValueError("evaluation.persistence_summary must be a separate JSON file.")
    if feature_summary.suffix.lower() != ".json" or feature_summary.resolve() in {
        quality_summary.resolve(), exploration_summary.resolve(), target_summary.resolve(), persistence_summary.resolve(),
    }:
        raise ValueError("forecast.feature_summary must be a separate JSON file.")
    if preprocessing_summary.suffix.lower() != ".json" or preprocessing_summary.resolve() in {
        quality_summary.resolve(), exploration_summary.resolve(), target_summary.resolve(),
        persistence_summary.resolve(), feature_summary.resolve(),
    }:
        raise ValueError("evaluation.preprocessing_summary must be a separate JSON file.")
    if ridge_summary.suffix.lower() != ".json" or ridge_summary.resolve() in {
        quality_summary.resolve(), exploration_summary.resolve(), target_summary.resolve(),
        persistence_summary.resolve(), feature_summary.resolve(), preprocessing_summary.resolve(),
    }:
        raise ValueError("evaluation.ridge_summary must be a separate JSON file.")
    if boosting_summary.suffix.lower() != ".json" or boosting_summary.resolve() in {
        quality_summary.resolve(), exploration_summary.resolve(), target_summary.resolve(),
        persistence_summary.resolve(), feature_summary.resolve(), preprocessing_summary.resolve(),
        ridge_summary.resolve(),
    }:
        raise ValueError("evaluation.boosting.summary must be a separate JSON file.")
    if forest_summary.suffix.lower() != ".json" or forest_summary.resolve() in {
        quality_summary.resolve(), exploration_summary.resolve(), target_summary.resolve(),
        persistence_summary.resolve(), feature_summary.resolve(), preprocessing_summary.resolve(),
        ridge_summary.resolve(), boosting_summary.resolve(), holdout_summary.resolve(),
    }:
        raise ValueError("evaluation.forest.summary must be a separate JSON file.")
    if holdout_summary.suffix.lower() != ".json" or holdout_summary.resolve() in {
        quality_summary.resolve(), exploration_summary.resolve(), target_summary.resolve(),
        persistence_summary.resolve(), feature_summary.resolve(), preprocessing_summary.resolve(),
        ridge_summary.resolve(), boosting_summary.resolve(),
    }:
        raise ValueError("evaluation.holdout_summary must be a separate JSON file.")
    if uncertainty_summary.suffix.lower() != ".json" or uncertainty_summary.resolve() in {
        quality_summary.resolve(), exploration_summary.resolve(), target_summary.resolve(),
        persistence_summary.resolve(), feature_summary.resolve(), preprocessing_summary.resolve(),
        ridge_summary.resolve(), boosting_summary.resolve(), holdout_summary.resolve(),
    }:
        raise ValueError("evaluation.bootstrap.summary must be a separate JSON file.")
    if (
        report_source.suffix.lower() != ".md" or report_output.suffix.lower() != ".pdf"
        or (compact_source is not None and compact_source.suffix.lower() != ".md")
    ):
        raise ValueError("report.source must be a Markdown file and report.output a PDF file.")

    report_config = ReportConfig(report_source, report_output, font_dir, cover, compact_source)
    return ProjectConfig(
        raw_dir, quality_summary, exploration_summary, target_summary, feature_summary, tuple(pm25_lags), horizon_hours, test_start,
        tuple(validation_starts), persistence_summary, preprocessing_summary, float(ridge_alpha), ridge_summary,
        forest, forest_summary, boosting, boosting_summary, knn, knn_summary, holdout_summary, bootstrap, uncertainty_summary, primary_metric, report_config,
    )
