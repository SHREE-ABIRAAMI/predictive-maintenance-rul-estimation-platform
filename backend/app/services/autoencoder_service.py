"""
Phase 4: Autoencoder Anomaly Detection Service
Implements a PyTorch MLP Autoencoder trained on nominal (early-cycle) sensor readings.
Anomalies and sensor degradation are identified via sensor reconstruction error (MSE),
providing dynamic anomaly scoring and comparison against Isolation Forest.
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.preprocessing import StandardScaler
import joblib

logger = logging.getLogger(__name__)

MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "models")
os.makedirs(MODELS_DIR, exist_ok=True)

class SensorAutoencoder(nn.Module):
    def __init__(self, input_dim: int, hidden_dim: int = 16, latent_dim: int = 8):
        super(SensorAutoencoder, self).__init__()
        # Encoder
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, latent_dim),
            nn.ReLU()
        )
        # Decoder
        self.decoder = nn.Sequential(
            nn.Linear(latent_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, input_dim)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        latent = self.encoder(x)
        reconstructed = self.decoder(latent)
        return reconstructed

class AutoencoderAnomalyService:
    def __init__(self):
        self.model: Optional[SensorAutoencoder] = None
        self.scaler: Optional[StandardScaler] = None
        self.feature_names: List[str] = []
        self.threshold: float = 0.5
        self.model_path = os.path.join(MODELS_DIR, "sensor_autoencoder.pt")
        self.scaler_path = os.path.join(MODELS_DIR, "autoencoder_scaler.joblib")
        self.meta_path = os.path.join(MODELS_DIR, "autoencoder_meta.json")
        self.load_artifacts_if_exist()

    def load_artifacts_if_exist(self):
        try:
            if os.path.exists(self.model_path) and os.path.exists(self.scaler_path) and os.path.exists(self.meta_path):
                with open(self.meta_path, "r") as f:
                    meta = json.load(f)
                self.feature_names = meta.get("feature_names", [])
                self.threshold = meta.get("threshold", 0.5)
                self.scaler = joblib.load(self.scaler_path)
                input_dim = len(self.feature_names)
                self.model = SensorAutoencoder(input_dim=input_dim)
                self.model.load_state_dict(torch.load(self.model_path, map_location=torch.device("cpu")))
                self.model.eval()
                logger.info("Successfully loaded trained Autoencoder model.")
        except Exception as e:
            logger.warning(f"Could not load Autoencoder model: {e}")

    def train(self, df: pd.DataFrame, feature_cols: Optional[List[str]] = None, epochs: int = 25, batch_size: int = 64, lr: float = 0.005) -> Dict[str, Any]:
        """
        Train autoencoder on nominal data (e.g. cycle <= 50 or healthy engine states).
        """
        if feature_cols is None:
            # Active sensors excluding flatline ones
            flatline = ["s1", "s5", "s10", "s16", "s18", "s19"]
            feature_cols = [c for c in df.columns if c.startswith("s") and c not in flatline]

        self.feature_names = feature_cols
        
        # Filter for early cycles (nominal baseline operations)
        nominal_df = df[df["cycle"] <= 50] if "cycle" in df.columns else df
        if len(nominal_df) < 100:
            nominal_df = df

        X = nominal_df[feature_cols].values
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)

        tensor_x = torch.tensor(X_scaled, dtype=torch.float32)
        dataset = TensorDataset(tensor_x, tensor_x)
        loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

        self.model = SensorAutoencoder(input_dim=len(feature_cols))
        optimizer = torch.optim.Adam(self.model.parameters(), lr=lr)
        criterion = nn.MSELoss()

        self.model.train()
        for epoch in range(epochs):
            total_loss = 0.0
            for batch_x, _ in loader:
                optimizer.zero_grad()
                reconstructed = self.model(batch_x)
                loss = criterion(reconstructed, batch_x)
                loss.backward()
                optimizer.step()
                total_loss += loss.item() * len(batch_x)

        self.model.eval()
        with torch.no_grad():
            reconstructed_nominal = self.model(tensor_x)
            nominal_errors = torch.mean((reconstructed_nominal - tensor_x) ** 2, dim=1).numpy()
            # 97.5th percentile as anomaly threshold
            self.threshold = float(np.percentile(nominal_errors, 97.5))

        # Save artifacts
        torch.save(self.model.state_dict(), self.model_path)
        joblib.dump(self.scaler, self.scaler_path)
        meta = {
            "feature_names": self.feature_names,
            "threshold": self.threshold,
            "nominal_mse_mean": float(np.mean(nominal_errors)),
            "nominal_mse_std": float(np.std(nominal_errors))
        }
        with open(self.meta_path, "w") as f:
            json.dump(meta, f, indent=2)

        return {
            "status": "success",
            "epochs": epochs,
            "threshold": self.threshold,
            "features_used": self.feature_names,
            "samples_trained": len(nominal_df)
        }

    def score_samples(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Compute reconstruction error for each row and detect anomalous cycles.
        """
        if self.model is None or self.scaler is None:
            raise RuntimeError("Autoencoder model not loaded or trained.")

        missing_cols = [c for c in self.feature_names if c not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required sensor columns: {missing_cols}")

        X = df[self.feature_names].values
        X_scaled = self.scaler.transform(X)
        tensor_x = torch.tensor(X_scaled, dtype=torch.float32)

        self.model.eval()
        with torch.no_grad():
            reconstructed = self.model(tensor_x)
            per_sensor_error = (reconstructed - tensor_x) ** 2
            mse_scores = torch.mean(per_sensor_error, dim=1).numpy()

        is_anomaly = mse_scores > self.threshold
        anomaly_count = int(np.sum(is_anomaly))
        anomaly_pct = float(anomaly_count / len(df) * 100)

        # Feature contribution to reconstruction error
        mean_sensor_errors = torch.mean(per_sensor_error, dim=0).numpy().tolist()
        top_contributing_sensors = [
            {"sensor": s, "reconstruction_mse": float(err)}
            for s, err in sorted(zip(self.feature_names, mean_sensor_errors), key=lambda x: x[1], reverse=True)[:5]
        ]

        return {
            "total_cycles": len(df),
            "anomalous_cycles": anomaly_count,
            "anomaly_rate_percent": round(anomaly_pct, 2),
            "threshold": round(self.threshold, 4),
            "mean_reconstruction_error": round(float(np.mean(mse_scores)), 4),
            "max_reconstruction_error": round(float(np.max(mse_scores)), 4),
            "top_contributing_sensors": top_contributing_sensors,
            "scores_preview": [round(float(s), 4) for s in mse_scores[-10:]]
        }

autoencoder_service = AutoencoderAnomalyService()
