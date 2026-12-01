"""
Phase 4: ML Experiment Tracking Service
Maintains reproducible logs of model architecture, hyperparameters, training dates,
and evaluation metrics across baseline models, Random Forest, XGBoost, and PyTorch LSTM.
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "models")
os.makedirs(MODELS_DIR, exist_ok=True)
TRACKER_LOG = os.path.join(MODELS_DIR, "experiment_history.json")

class ExperimentTracker:
    def __init__(self):
        self.experiments: List[Dict[str, Any]] = []
        self._load_history()

    def _load_history(self):
        if os.path.exists(TRACKER_LOG):
            try:
                with open(TRACKER_LOG, "r") as f:
                    self.experiments = json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load experiment history: {e}")
                self.experiments = []

    def _save_history(self):
        try:
            with open(TRACKER_LOG, "w") as f:
                json.dump(self.experiments, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save experiment history: {e}")

    def log_experiment(self, model_name: str, parameters: Dict[str, Any], metrics: Dict[str, Any], tags: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Record training run with metrics (RMSE, MAE, NASA Score) and parameters.
        """
        exp_id = f"EXP-{len(self.experiments) + 1:04d}-{model_name.upper()}"
        entry = {
            "experiment_id": exp_id,
            "timestamp": datetime.now().isoformat(),
            "model_name": model_name,
            "parameters": parameters,
            "metrics": metrics,
            "tags": tags or {"framework": "PredictMaint-Phase4"}
        }
        self.experiments.append(entry)
        self._save_history()
        return entry

    def get_experiments(self) -> List[Dict[str, Any]]:
        return self.experiments

    def get_leaderboard(self) -> List[Dict[str, Any]]:
        """
        Rank experiments by lowest RMSE.
        """
        sorted_exps = sorted(
            [e for e in self.experiments if "rmse" in e.get("metrics", {})],
            key=lambda x: x["metrics"]["rmse"]
        )
        return sorted_exps

experiment_tracker = ExperimentTracker()
