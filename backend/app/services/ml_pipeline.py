"""
ML Pipeline for Remaining Useful Life (RUL) Estimation.
Implements:
1. Piecewise Linear RUL Target Generation (clipped at max threshold, e.g. 125 cycles).
2. Rolling window feature engineering (mean, std, min, max, delta from start).
3. Feature selection (filtering flatline/constant sensors).
4. Training Random Forest Regressor & XGBoost Regressor.
5. Model evaluation: RMSE, MAE, and NASA asymmetric scoring function:
   S = sum(exp(d/13)-1 if d < 0 else exp(d/10)-1), where d = y_pred - y_true.
6. Artifact persistence (saving/loading models & feature transformers).
"""

import os
import json
import joblib
from typing import Dict, Tuple, List, Optional, Any
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error

from app.services.dataset_loader import FLATLINE_SENSORS_FD001

RUL_CLIP_THRESHOLD = 125
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ml_artifacts")

# Useful sensors with actual degradation dynamics in FD001
ACTIVE_SENSORS = [
    "s2", "s3", "s4", "s7", "s8", "s9", "s11", "s12",
    "s13", "s14", "s15", "s17", "s20", "s21"
]

def calculate_nasa_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    NASA Asymmetric Scoring Function for C-MAPSS:
    Penalizes late predictions (optimistic RUL) more heavily than early predictions (pessimistic RUL).
    d = y_pred - y_true
    S = sum(exp(-d/13) - 1 for d < 0) + sum(exp(d/10) - 1 for d >= 0)
    """
    d = y_pred - y_true
    score = 0.0
    for diff in d:
        if diff < 0:
            score += float(np.exp(-diff / 13.0) - 1.0)
        else:
            score += float(np.exp(diff / 10.0) - 1.0)
    return float(score)

def add_rul_target(df: pd.DataFrame, clip_threshold: int = RUL_CLIP_THRESHOLD) -> pd.DataFrame:
    """
    Computes piecewise linear RUL for run-to-failure training data.
    At engine failure cycle N, RUL=0.
    For cycle t, RUL_unclipped = N - t.
    Target RUL = min(clip_threshold, RUL_unclipped).
    """
    df = df.copy()
    # Find max cycle per engine
    max_cycles = df.groupby("engine_id")["cycle"].max().reset_index()
    max_cycles.columns = ["engine_id", "max_cycle"]
    df = df.merge(max_cycles, on="engine_id", how="left")
    df["RUL_raw"] = df["max_cycle"] - df["cycle"]
    df["RUL"] = df["RUL_raw"].clip(upper=clip_threshold)
    df.drop(columns=["max_cycle", "RUL_raw"], inplace=True)
    return df

def extract_features(df: pd.DataFrame, window_sizes: List[int] = [5, 10]) -> Tuple[pd.DataFrame, List[str]]:
    """
    Generates time-series feature engineering per engine:
    - Raw active sensor measurements.
    - Rolling window mean and std.
    - Cumulative delta from initial baseline (cycle 1-5 mean).
    """
    df = df.sort_values(by=["engine_id", "cycle"]).copy()
    feature_cols = list(ACTIVE_SENSORS)

    # 1. Rolling statistics
    for w in window_sizes:
        for sensor in ACTIVE_SENSORS:
            roll_mean_col = f"{sensor}_roll_mean_{w}"
            roll_std_col = f"{sensor}_roll_std_{w}"
            
            # Compute rolling features per engine without future leakage
            df[roll_mean_col] = df.groupby("engine_id")[sensor].transform(
                lambda x: x.rolling(window=w, min_periods=1).mean()
            )
            df[roll_std_col] = df.groupby("engine_id")[sensor].transform(
                lambda x: x.rolling(window=w, min_periods=1).std().fillna(0.0)
            )
            feature_cols.extend([roll_mean_col, roll_std_col])

    # 2. Cumulative degradation offset from healthy baseline (first 5 cycles mean)
    for sensor in ACTIVE_SENSORS:
        baseline_col = f"{sensor}_baseline"
        diff_col = f"{sensor}_diff_baseline"
        
        # Calculate healthy baseline per engine (first 5 cycles)
        healthy_baseline = df[df["cycle"] <= 5].groupby("engine_id")[sensor].mean().to_dict()
        df[baseline_col] = df["engine_id"].map(healthy_baseline)
        # In case an engine has no cycles <= 5, fill with overall sensor mean
        df[baseline_col] = df[baseline_col].fillna(df[sensor].mean())
        df[diff_col] = df[sensor] - df[baseline_col]
        df.drop(columns=[baseline_col], inplace=True)
        feature_cols.append(diff_col)

    return df, feature_cols

class RULModelPipeline:
    def __init__(self, algorithm: str = "RandomForest"):
        self.algorithm = algorithm
        self.model = None
        self.feature_cols: List[str] = []
        self.metrics: Dict[str, float] = {}

    def train(self, train_df: pd.DataFrame) -> Dict[str, float]:
        """
        Trains model on C-MAPSS dataset.
        Splits into 80% train engines and 20% validation engines to avoid data leakage.
        """
        os.makedirs(MODEL_DIR, exist_ok=True)
        # 1. Target generation
        labeled_df = add_rul_target(train_df, clip_threshold=RUL_CLIP_THRESHOLD)
        
        # 2. Feature engineering
        feat_df, self.feature_cols = extract_features(labeled_df)

        # 3. Engine-based train/val split
        unique_engines = feat_df["engine_id"].unique()
        np.random.seed(42)
        shuffled_eids = np.random.permutation(unique_engines)
        split_idx = int(0.8 * len(shuffled_eids))
        train_eids = shuffled_eids[:split_idx]
        val_eids = shuffled_eids[split_idx:]

        train_data = feat_df[feat_df["engine_id"].isin(train_eids)]
        val_data = feat_df[feat_df["engine_id"].isin(val_eids)]

        X_train, y_train = train_data[self.feature_cols], train_data["RUL"]
        X_val, y_val = val_data[self.feature_cols], val_data["RUL"]

        # 4. Fit model
        if self.algorithm == "RandomForest":
            self.model = RandomForestRegressor(
                n_estimators=100,
                max_depth=15,
                min_samples_split=5,
                n_jobs=4,
                random_state=42
            )
        elif self.algorithm == "XGBoost":
            self.model = XGBRegressor(
                n_estimators=120,
                max_depth=6,
                learning_rate=0.08,
                n_jobs=4,
                random_state=42
            )
        else:
            raise ValueError(f"Unsupported algorithm: {self.algorithm}")

        self.model.fit(X_train, y_train)

        # 5. Validation evaluation
        val_preds = self.model.predict(X_val)
        val_preds = np.clip(val_preds, 0, RUL_CLIP_THRESHOLD)

        rmse = float(np.sqrt(mean_squared_error(y_val, val_preds)))
        mae = float(mean_absolute_error(y_val, val_preds))
        nasa_score = calculate_nasa_score(y_val.values, val_preds)

        self.metrics = {
            "rmse": round(rmse, 2),
            "mae": round(mae, 2),
            "nasa_score": round(nasa_score, 2),
            "val_samples": len(val_data),
            "train_samples": len(train_data)
        }

        # Save artifacts
        self.save(f"{self.algorithm.lower()}_rul.joblib")
        return self.metrics

    def predict(self, engine_records: pd.DataFrame) -> Tuple[float, float, float]:
        """
        Takes raw engine telemetry records up to current cycle,
        computes features, and predicts remaining useful life.
        Returns (predicted_rul, lower_bound, upper_bound)
        """
        if self.model is None or not self.feature_cols:
            raise RuntimeError("Model is not trained or loaded.")

        feat_df, _ = extract_features(engine_records)
        latest_row = feat_df.iloc[[-1]][self.feature_cols]
        raw_pred = float(self.model.predict(latest_row)[0])
        pred_rul = float(np.clip(raw_pred, 0, RUL_CLIP_THRESHOLD))

        # Statistical confidence bounds based on validation RMSE
        margin = self.metrics.get("rmse", 15.0) * 1.28  # 80% confidence interval
        lower_bound = max(0.0, pred_rul - margin)
        upper_bound = pred_rul + margin

        return round(pred_rul, 1), round(lower_bound, 1), round(upper_bound, 1)

    def save(self, filename: str):
        filepath = os.path.join(MODEL_DIR, filename)
        meta_filepath = os.path.join(MODEL_DIR, f"{filename}.json")
        payload = {
            "algorithm": self.algorithm,
            "feature_cols": self.feature_cols,
            "metrics": self.metrics,
            "model": self.model
        }
        joblib.dump(payload, filepath)
        with open(meta_filepath, "w") as f:
            json.dump({
                "algorithm": self.algorithm,
                "feature_count": len(self.feature_cols),
                "metrics": self.metrics,
                "active_sensors": ACTIVE_SENSORS
            }, f, indent=2)

    @classmethod
    def load(cls, filename: str) -> "RULModelPipeline":
        filepath = os.path.join(MODEL_DIR, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model file not found at {filepath}")
        payload = joblib.load(filepath)
        instance = cls(algorithm=payload["algorithm"])
        instance.feature_cols = payload["feature_cols"]
        instance.metrics = payload["metrics"]
        instance.model = payload["model"]
        return instance



rul_pipeline = RULModelPipeline()
ml_service = rul_pipeline
