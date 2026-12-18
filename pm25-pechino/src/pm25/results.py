"""Read the saved results of the pipeline steps, checked against the current configuration."""

from typing import NamedTuple

from pm25.baselines import BaselineSummary, read_baseline
from pm25.boosting import BoostingSummary, read_boosting
from pm25.config import ProjectConfig
from pm25.data_checks import DataSummary, read_summary
from pm25.exploration import ExplorationSummary, read_exploration
from pm25.features import FeatureSummary, read_features
from pm25.forest import ForestSummary, read_forest
from pm25.holdout import HoldoutSummary, read_holdout
from pm25.knn import KnnSummary, read_knn
from pm25.preprocessing import PreprocessingSummary, read_preprocessing
from pm25.ridge import RidgeSummary, read_ridge
from pm25.targets import TargetSummary, read_targets


class SavedResults(NamedTuple):
    """Summaries written by the pipeline, listed in the order in which the steps run."""

    quality: DataSummary
    exploration: ExplorationSummary
    targets: TargetSummary
    baseline: BaselineSummary
    features: FeatureSummary
    preprocessing: PreprocessingSummary
    ridge: RidgeSummary
    forest: ForestSummary
    boosting: BoostingSummary
    knn: KnnSummary
    holdout: HoldoutSummary


def read_model_validation(config: ProjectConfig) -> tuple[RidgeSummary, ForestSummary, BoostingSummary, KnnSummary]:
    ridge = read_ridge(
        config.ridge_summary, alpha=config.ridge_alpha, horizon_hours=config.horizon_hours,
        test_start=config.test_start, validation_starts=config.validation_starts, pm25_lags=config.pm25_lags,
    )
    forest = read_forest(
        config.forest_summary, config=config.forest, horizon_hours=config.horizon_hours,
        test_start=config.test_start, validation_starts=config.validation_starts, pm25_lags=config.pm25_lags,
    )
    boosting = read_boosting(
        config.boosting_summary, config=config.boosting, horizon_hours=config.horizon_hours,
        test_start=config.test_start, validation_starts=config.validation_starts, pm25_lags=config.pm25_lags,
    )
    knn = read_knn(
        config.knn_summary, config=config.knn, horizon_hours=config.horizon_hours,
        test_start=config.test_start, validation_starts=config.validation_starts, pm25_lags=config.pm25_lags,
    )
    return ridge, forest, boosting, knn


def read_results(config: ProjectConfig) -> SavedResults:
    """Read every summary needed by the reports and by the oral script."""
    forecast = {"horizon_hours": config.horizon_hours, "test_start": config.test_start}
    folds = {**forecast, "validation_starts": config.validation_starts}
    quality = read_summary(config.quality_summary, test_start=config.test_start)
    exploration = read_exploration(config.exploration_summary, test_start=config.test_start)
    targets = read_targets(config.target_summary, **forecast)
    baseline = read_baseline(config.persistence_summary, **folds)
    features = read_features(config.feature_summary, **forecast, pm25_lags=config.pm25_lags)
    preprocessing = read_preprocessing(config.preprocessing_summary, **folds, pm25_lags=config.pm25_lags)
    ridge, forest, boosting, knn = read_model_validation(config)
    return SavedResults(
        quality, exploration, targets, baseline, features, preprocessing, ridge, forest, boosting, knn, read_holdout(config)
    )
