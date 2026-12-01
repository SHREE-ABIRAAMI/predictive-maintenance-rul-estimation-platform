import pytest
import os
import numpy as np
import pandas as pd
from app.services.dataset_loader import load_cmapss_data
from app.services.ml_pipeline import RULModelPipeline, add_rul_target, calculate_nasa_score
from app.services.anomaly_service import AnomalyDetector

@pytest.fixture(scope="module")
def train_data():
    data_path = "data/raw/train_FD001.txt"
    if not os.path.exists(data_path):
        from app.services.dataset_loader import generate_cmapss_fd001_synthetic
        generate_cmapss_fd001_synthetic()
    return load_cmapss_data(data_path)

def test_rul_target_piecewise_clipping(train_data):
    df_rul = add_rul_target(train_data, clip_threshold=125)
    assert "RUL" in df_rul.columns
    # Check that maximum RUL does not exceed 125
    assert df_rul["RUL"].max() <= 125.0
    # Check that failure cycle has RUL == 0
    engine1 = df_rul[df_rul["engine_id"] == 1]
    last_cycle = engine1.iloc[-1]
    assert last_cycle["RUL"] == 0.0

def test_nasa_asymmetric_scoring():
    y_true = np.array([50.0, 50.0])
    # Pessimistic prediction (early): penalty is small
    y_pred_early = np.array([45.0, 45.0])
    score_early = calculate_nasa_score(y_true, y_pred_early)

    # Optimistic prediction (late): penalty is severe
    y_pred_late = np.array([55.0, 55.0])
    score_late = calculate_nasa_score(y_true, y_pred_late)

    assert score_late > score_early, "NASA score must penalize late predictions more heavily"

def test_train_and_predict_random_forest(train_data):
    # Train on subset of engines for fast test verification
    subset = train_data[train_data["engine_id"] <= 20].copy()
    pipeline = RULModelPipeline(algorithm="RandomForest")
    metrics = pipeline.train(subset)

    assert "rmse" in metrics
    assert "mae" in metrics
    assert metrics["rmse"] < 40.0

    # Predict for engine 1
    engine1 = subset[subset["engine_id"] == 1]
    pred_rul, lower, upper = pipeline.predict(engine1)
    assert 0.0 <= pred_rul <= 125.0
    assert lower <= pred_rul <= upper

def test_anomaly_detector_scoring(train_data):
    detector = AnomalyDetector()
    detector.fit(train_data)
    
    # Early cycle (cycle 5) should be normal
    early_row = train_data[(train_data["engine_id"] == 1) & (train_data["cycle"] == 5)].iloc[0]
    is_ano_early, score_early, _ = detector.score_record(early_row)
    assert score_early < 0.65

    # Late cycle before failure (cycle max) should exhibit higher anomaly score
    late_row = train_data[train_data["engine_id"] == 1].iloc[-1]
    is_ano_late, score_late, _ = detector.score_record(late_row)
    assert score_late > score_early, "Late operational cycle should show higher degradation score"

