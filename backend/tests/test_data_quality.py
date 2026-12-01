import pytest
import numpy as np
import pandas as pd
from app.services.data_quality import validate_dataset, EXPECTED_RANGES
from app.services.dataset_loader import FLATLINE_SENSORS_FD001

def test_flatline_sensor_detection():
    # Construct synthetic data where s1, s5 are flatlined and s2 has normal variance
    df = pd.DataFrame({
        "engine_id": [1, 1, 1, 1, 1],
        "cycle": [1, 2, 3, 4, 5],
        "s1": [518.67, 518.67, 518.67, 518.67, 518.67], # Constant
        "s2": [642.1, 642.5, 643.0, 643.4, 643.9],     # Active
        "s5": [14.62, 14.62, 14.62, 14.62, 14.62]      # Constant
    })
    report = validate_dataset(df, dataset_name="Test Synthetic")
    assert "s1" in report.flatline_sensors
    assert "s5" in report.flatline_sensors
    assert "s2" not in report.flatline_sensors

def test_sequence_anomaly_detection():
    # Construct invalid non-monotonic cycle sequence
    df = pd.DataFrame({
        "engine_id": [1, 1, 1],
        "cycle": [1, 3, 2], # Invalid order
        "s1": [500.0, 500.0, 500.0]
    })
    report = validate_dataset(df, dataset_name="Corrupted Sequence")
    assert report.invalid_sequences_count > 0
    assert not report.is_passed

def test_spike_detection():
    # Insert a 4-sigma spike
    normal_vals = list(np.random.normal(640, 1.0, 100))
    normal_vals.append(720.0) # Huge spike
    df = pd.DataFrame({
        "engine_id": [1] * 101,
        "cycle": list(range(1, 102)),
        "s2": normal_vals
    })
    report = validate_dataset(df, dataset_name="Spike Test")
    assert report.total_spikes_count >= 1

