import pytest
from app.services.health_service import (
    compute_health_index, classify_risk, compute_priority_score, estimate_downtime_cost
)

def test_risk_classification():
    assert classify_risk(predicted_rul=15.0, anomaly_score=0.4) == "CRITICAL"
    assert classify_risk(predicted_rul=35.0, anomaly_score=0.3) == "HIGH"
    assert classify_risk(predicted_rul=65.0, anomaly_score=0.2) == "MEDIUM"
    assert classify_risk(predicted_rul=95.0, anomaly_score=0.1) == "LOW"
    assert classify_risk(predicted_rul=120.0, anomaly_score=0.05) == "HEALTHY"

def test_health_index_degradation():
    healthy = compute_health_index(predicted_rul=125.0, anomaly_score=0.05)
    degraded = compute_health_index(predicted_rul=20.0, anomaly_score=0.85)
    assert healthy > 90.0
    assert degraded < 30.0

def test_maintenance_priority_ordering():
    # Engine A: critical low RUL, high anomaly
    p_critical = compute_priority_score(predicted_rul=12.0, anomaly_score=0.9, risk_level="CRITICAL")
    # Engine B: healthy high RUL, low anomaly
    p_healthy = compute_priority_score(predicted_rul=120.0, anomaly_score=0.1, risk_level="HEALTHY")

    assert p_critical > p_healthy, "Critical asset must receive higher maintenance priority score"

def test_downtime_cost_scaling():
    cost_critical = estimate_downtime_cost("CRITICAL", predicted_rul=10.0)
    cost_healthy = estimate_downtime_cost("HEALTHY", predicted_rul=120.0)
    assert cost_critical > cost_healthy

