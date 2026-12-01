"""
Anomaly Detection Service using Isolation Forest.
Detects multidimensional abnormal sensor patterns indicative of early component wear
(high temperatures, abnormal pressure drops, high core speed vibration).
"""

import os
import joblib
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from app.services.ml_pipeline import ACTIVE_SENSORS

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ml_artifacts")

class AnomalyDetector:
    def __init__(self, contamination: float = 0.08):
        self.contamination = contamination
        self.model: IsolationForest = None
        self.feature_cols = ACTIVE_SENSORS
        self.baseline_stats: Dict[str, Dict[str, float]] = {}

    def fit(self, df: pd.DataFrame):
        """
        Fits Isolation Forest on healthy baseline operational cycles (e.g. cycles <= 30),
        or on the full training fleet to learn standard operational envelope.
        """
        os.makedirs(MODEL_DIR, exist_ok=True)
        # Filter for early cycles (healthy baseline)
        healthy_df = df[df["cycle"] <= 35] if "cycle" in df.columns else df
        if len(healthy_df) < 50:
            healthy_df = df

        X = healthy_df[self.feature_cols].copy()
        
        # Calculate baseline means and stds
        for col in self.feature_cols:
            self.baseline_stats[col] = {
                "mean": float(X[col].mean()),
                "std": float(X[col].std(ddof=0)) or 1.0
            }

        self.model = IsolationForest(
            n_estimators=100,
            contamination=self.contamination,
            random_state=42,
            n_jobs=4
        )
        self.model.fit(X)
        self.save("isolation_forest_anomaly.joblib")

    def score_record(self, record_row: pd.Series) -> Tuple[bool, float, List[str]]:
        """
        Scores a single telemetry cycle or latest state.
        Returns:
            is_anomaly (bool): True if flagged as anomaly.
            anomaly_score (float): Normalized score [0.0, 1.0] where 1.0 is severe anomaly.
            contributing_sensors (List[str]): Sensors deviating most from healthy mean.
        """
        if self.model is None:
            self.load_or_fit_default()

        x_vec = pd.DataFrame([record_row[self.feature_cols]])
        # raw decision function: negative values indicate anomaly
        raw_score = float(self.model.decision_function(x_vec)[0])
        # Normalize roughly to 0..1 scale (higher = more anomalous)
        # raw_score typically ranges from -0.3 (very anomalous) to +0.2 (very normal)
        anomaly_score = float(np.clip(1.0 - (raw_score + 0.25) / 0.5, 0.0, 1.0))
        is_anomaly = bool(raw_score < 0.0 or anomaly_score > 0.6)

        # Identify key deviating sensors (> 2.5 sigma)
        deviating_sensors = []
        for col in self.feature_cols:
            stat = self.baseline_stats.get(col, {"mean": 0.0, "std": 1.0})
            z = abs((record_row[col] - stat["mean"]) / stat["std"])
            if z > 2.5:
                deviating_sensors.append(col)

        return is_anomaly, round(anomaly_score, 3), deviating_sensors

    def save(self, filename: str):
        filepath = os.path.join(MODEL_DIR, filename)
        joblib.dump({
            "model": self.model,
            "feature_cols": self.feature_cols,
            "baseline_stats": self.baseline_stats,
            "contamination": self.contamination
        }, filepath)

    def load_or_fit_default(self):
        filepath = os.path.join(MODEL_DIR, "isolation_forest_anomaly.joblib")
        if os.path.exists(filepath):
            payload = joblib.load(filepath)
            self.model = payload["model"]
            self.feature_cols = payload["feature_cols"]
            self.baseline_stats = payload["baseline_stats"]
            self.contamination = payload.get("contamination", 0.08)
        else:
            # Fallback quick baseline initialization
            self.model = IsolationForest(n_estimators=50, random_state=42)
            dummy_data = pd.DataFrame(np.zeros((10, len(self.feature_cols))), columns=self.feature_cols)
            self.model.fit(dummy_data)

