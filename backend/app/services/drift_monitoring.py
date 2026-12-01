"""
Phase 4: Sensor Drift & Data Distribution Monitoring Service
Detects statistical concept drift between baseline operational batches and new telemetry
using Kolmogorov-Smirnov (KS) test and Population Stability Index (PSI).
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
from scipy import stats

logger = logging.getLogger(__name__)

class DriftMonitoringService:
    def __init__(self, p_value_threshold: float = 0.05):
        self.p_value_threshold = p_value_threshold

    def calculate_psi(self, baseline: np.ndarray, current: np.ndarray, num_buckets: int = 10) -> float:
        """
        Calculate Population Stability Index (PSI) between two distributions.
        PSI < 0.1: No shift
        0.1 <= PSI < 0.2: Moderate shift
        PSI >= 0.2: Significant distribution shift
        """
        if len(baseline) == 0 or len(current) == 0:
            return 0.0

        percentiles = np.linspace(0, 100, num_buckets + 1)
        breakpoints = np.percentile(baseline, percentiles)
        breakpoints[0] -= 1e-5
        breakpoints[-1] += 1e-5

        base_counts = np.histogram(baseline, bins=breakpoints)[0] + 1e-4
        curr_counts = np.histogram(current, bins=breakpoints)[0] + 1e-4

        base_pct = base_counts / np.sum(base_counts)
        curr_pct = curr_counts / np.sum(curr_counts)

        psi = np.sum((curr_pct - base_pct) * np.log(curr_pct / base_pct))
        return float(psi)

    def analyze_sensor_drift(self, baseline_df: pd.DataFrame, current_df: pd.DataFrame, sensors: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Runs KS 2-sample test and PSI across all telemetry sensors.
        """
        if sensors is None:
            # Active non-flatline sensors
            flatline = ["s1", "s5", "s10", "s16", "s18", "s19"]
            sensors = [c for c in baseline_df.columns if c.startswith("s") and c not in flatline]

        drift_results = []
        drift_detected_count = 0

        for s in sensors:
            if s not in baseline_df.columns or s not in current_df.columns:
                continue

            base_vals = baseline_df[s].dropna().values
            curr_vals = current_df[s].dropna().values

            if len(base_vals) < 10 or len(curr_vals) < 10:
                continue

            # Two-sample Kolmogorov-Smirnov test
            ks_stat, p_value = stats.ks_2samp(base_vals, curr_vals)
            psi_score = self.calculate_psi(base_vals, curr_vals)

            is_drift = bool(p_value < self.p_value_threshold and psi_score > 0.1)
            if is_drift:
                drift_detected_count += 1

            status = "STABLE"
            if psi_score >= 0.2:
                status = "CRITICAL_DRIFT"
            elif psi_score >= 0.1 or p_value < self.p_value_threshold:
                status = "WARNING_DRIFT"

            drift_results.append({
                "sensor": s,
                "ks_statistic": round(float(ks_stat), 4),
                "p_value": round(float(p_value), 5),
                "psi": round(float(psi_score), 4),
                "drift_status": status,
                "baseline_mean": round(float(np.mean(base_vals)), 2),
                "current_mean": round(float(np.mean(curr_vals)), 2),
                "baseline_std": round(float(np.std(base_vals)), 2),
                "current_std": round(float(np.std(curr_vals)), 2),
            })

        overall_drift_status = "STABLE"
        if drift_detected_count >= 3:
            overall_drift_status = "FLEET_DRIFT_DETECTED"
        elif drift_detected_count > 0:
            overall_drift_status = "LOCALIZED_DRIFT_WARNING"

        return {
            "overall_status": overall_drift_status,
            "drift_detected_count": drift_detected_count,
            "total_sensors_monitored": len(drift_results),
            "sensor_reports": drift_results
        }

drift_service = DriftMonitoringService()
