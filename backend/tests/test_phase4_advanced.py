import pytest
import os
import numpy as np
import pandas as pd
from app.services.dataset_loader import load_cmapss_data
from app.services.autoencoder_service import autoencoder_service
from app.services.xai_service import xai_service
from app.services.drift_monitoring import drift_service
from app.services.experiment_tracker import experiment_tracker
from app.services.ml_pipeline import rul_pipeline

@pytest.fixture(scope="module")
def train_data():
    data_path = "data/raw/train_FD001.txt"
    if not os.path.exists(data_path):
        from app.services.dataset_loader import generate_cmapss_fd001_synthetic
        generate_cmapss_fd001_synthetic()
    return load_cmapss_data(data_path)

def test_autoencoder_anomaly_detection_training_and_scoring(train_data):
    # Quick training on subset
    train_res = autoencoder_service.train(train_data, epochs=3, batch_size=64)
    assert train_res["status"] == "success"
    assert autoencoder_service.model is not None
    assert autoencoder_service.threshold > 0.0

    # Score engine 1
    engine_col = "engine_id" if "engine_id" in train_data.columns else "unit_number"
    engine1_df = train_data[train_data[engine_col] == 1]
    scores = autoencoder_service.score_samples(engine1_df)
    assert scores["total_cycles"] == len(engine1_df)
    assert "mean_reconstruction_error" in scores
    assert len(scores["top_contributing_sensors"]) > 0

def test_xai_feature_attribution(train_data):
    if rul_pipeline.model is None:
        rul_pipeline.train(train_data)

    engine_col = "engine_id" if "engine_id" in train_data.columns else "unit_number"
    engine1_df = train_data[train_data[engine_col] == 1]
    explanation = xai_service.explain_engine_prediction(engine1_df, model_name="RandomForest")
    assert explanation["engine_id"] == 1
    assert len(explanation["top_drivers"]) == 5
    assert "explanation_narrative" in explanation
    assert all("impact_percentage" in d for d in explanation["top_drivers"])

def test_drift_monitoring_service(train_data):
    baseline = train_data[train_data["cycle"] <= 50]
    current = train_data[train_data["cycle"] > 150]

    drift_report = drift_service.analyze_sensor_drift(baseline, current)
    assert "overall_status" in drift_report
    assert drift_report["total_sensors_monitored"] > 0
    assert len(drift_report["sensor_reports"]) > 0
    first_sensor = drift_report["sensor_reports"][0]
    assert "ks_statistic" in first_sensor
    assert "psi" in first_sensor

def test_experiment_tracker():
    entry = experiment_tracker.log_experiment(
        model_name="PyTest-Model",
        parameters={"n_estimators": 50},
        metrics={"rmse": 18.2, "mae": 14.1}
    )
    assert "experiment_id" in entry
    leaderboard = experiment_tracker.get_leaderboard()
    assert len(leaderboard) > 0
