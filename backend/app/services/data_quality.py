"""
Data Quality and Validation Engine.
Performs industrial sensor validation checks:
1. Missing value detection and reporting.
2. Duplicate record detection.
3. Invalid cycle sequence (non-monotonic or non-positive).
4. Flatlined sensors (variance below configurable threshold).
5. Sensor out-of-range checks.
6. 3-Sigma sudden spike / outlier detection.
7. Produces comprehensive Data Quality Report.
"""

from typing import Dict, List, Any
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field

# Normal expected ranges for C-MAPSS FD001 sensor values
EXPECTED_RANGES = {
    "setting_1": (-0.05, 0.05),
    "setting_2": (-0.01, 0.01),
    "setting_3": (90.0, 110.0),
    "s1": (500.0, 530.0),
    "s2": (630.0, 660.0),
    "s3": (1550.0, 1630.0),
    "s4": (1380.0, 1450.0),
    "s5": (13.0, 16.0),
    "s6": (20.0, 23.0),
    "s7": (540.0, 565.0),
    "s8": (2380.0, 2395.0),
    "s9": (8950.0, 9200.0),
    "s10": (1.1, 1.5),
    "s11": (46.0, 49.5),
    "s12": (515.0, 530.0),
    "s13": (2380.0, 2395.0),
    "s14": (8050.0, 8250.0),
    "s15": (8.2, 8.8),
    "s16": (0.01, 0.05),
    "s17": (385.0, 405.0),
    "s18": (2375.0, 2400.0),
    "s19": (95.0, 105.0),
    "s20": (37.0, 41.0),
    "s21": (22.0, 25.0),
}

class SensorQualitySummary(BaseModel):
    mean: float
    std: float
    min_val: float
    max_val: float
    is_flatline: bool
    out_of_range_count: int
    spike_count: int

class DataQualityReport(BaseModel):
    dataset_name: str
    total_records: int
    total_engines: int
    missing_values_count: int
    duplicate_records_count: int
    invalid_sequences_count: int
    flatline_sensors: List[str]
    total_out_of_range_count: int
    total_spikes_count: int
    sensor_summaries: Dict[str, SensorQualitySummary]
    is_passed: bool
    status_summary: str

def validate_dataset(df: pd.DataFrame, dataset_name: str = "NASA C-MAPSS FD001", flatline_std_threshold: float = 1e-4) -> DataQualityReport:
    """
    Executes all data quality checks on the incoming sensor DataFrame.
    """
    total_records = len(df)
    missing_count = int(df.isnull().sum().sum())
    duplicate_count = int(df.duplicated(subset=["engine_id", "cycle"]).sum())
    
    # 1. Sequence Validation: cycles must be strictly increasing per engine
    invalid_sequences = 0
    unique_engines = df["engine_id"].unique()
    for eid in unique_engines:
        engine_cycles = df[df["engine_id"] == eid]["cycle"].values
        diffs = np.diff(engine_cycles)
        if (engine_cycles <= 0).any() or (diffs <= 0).any():
            invalid_sequences += 1

    flatline_sensors = []
    sensor_summaries: Dict[str, SensorQualitySummary] = {}
    total_out_of_range = 0
    total_spikes = 0

    # 2. Sensor-level analysis
    sensor_cols = [c for c in df.columns if c.startswith("s") or c.startswith("setting_")]
    for col in sensor_cols:
        series = df[col].dropna()
        mean_val = float(series.mean())
        std_val = float(series.std(ddof=0)) if len(series) > 1 else 0.0
        min_val = float(series.min())
        max_val = float(series.max())

        is_flatline = bool(std_val < flatline_std_threshold)
        if is_flatline:
            flatline_sensors.append(col)

        # Range check
        out_of_range_cnt = 0
        if col in EXPECTED_RANGES:
            r_min, r_max = EXPECTED_RANGES[col]
            out_of_range_cnt = int(((series < r_min) | (series > r_max)).sum())
            total_out_of_range += out_of_range_cnt

        # 3-Sigma sudden spike check
        spike_cnt = 0
        if std_val > 1e-4:
            z_scores = np.abs((series - mean_val) / std_val)
            spike_cnt = int((z_scores > 3.29).sum())  # 99.9% normal threshold
            total_spikes += spike_cnt

        sensor_summaries[col] = SensorQualitySummary(
            mean=round(mean_val, 4),
            std=round(std_val, 4),
            min_val=round(min_val, 4),
            max_val=round(max_val, 4),
            is_flatline=is_flatline,
            out_of_range_count=out_of_range_cnt,
            spike_count=spike_cnt
        )

    # Validation criteria: no missing values, no duplicates, no invalid sequences
    is_passed = (missing_count == 0) and (duplicate_count == 0) and (invalid_sequences == 0)
    
    if is_passed:
        status_summary = (
            f"Dataset '{dataset_name}' validated successfully. {len(flatline_sensors)} constant sensors identified "
            f"({', '.join(flatline_sensors)}). Ready for ML feature extraction."
        )
    else:
        status_summary = (
            f"Validation anomalies detected: Missing={missing_count}, Duplicates={duplicate_count}, "
            f"Invalid sequences={invalid_sequences}."
        )

    return DataQualityReport(
        dataset_name=dataset_name,
        total_records=total_records,
        total_engines=len(unique_engines),
        missing_values_count=missing_count,
        duplicate_records_count=duplicate_count,
        invalid_sequences_count=invalid_sequences,
        flatline_sensors=flatline_sensors,
        total_out_of_range_count=total_out_of_range,
        total_spikes_count=total_spikes,
        sensor_summaries=sensor_summaries,
        is_passed=is_passed,
        status_summary=status_summary
    )

