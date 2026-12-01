"""
Health Assessment & Maintenance Prioritization Engine.
Calculates:
1. Engine Health Index (0 - 100%).
2. Risk Tier Classification: HEALTHY, LOW, MEDIUM, HIGH, CRITICAL.
3. Multi-Factor Maintenance Priority Score.
4. Estimated Downtime Cost Impact ($).
"""

from typing import Dict, Any, List
from pydantic import BaseModel

DEFAULT_HOURLY_DOWNTIME_COST = 8500.0  # Industry standard commercial turbofan downtime cost

class HealthAssessmentResult(BaseModel):
    engine_id: int
    current_cycle: int
    predicted_rul: float
    health_index: float          # 0% to 100%
    risk_level: str              # CRITICAL, HIGH, MEDIUM, LOW, HEALTHY
    anomaly_score: float         # 0.0 to 1.0
    is_anomaly: bool
    contributing_factors: List[str]

class PriorityRankingItem(BaseModel):
    rank: int
    engine_id: int
    priority_score: float        # 0 to 100 (higher means immediate maintenance required)
    risk_level: str
    predicted_rul: float
    estimated_downtime_cost: float
    urgency_reason: str

def compute_health_index(predicted_rul: float, anomaly_score: float, max_nominal_rul: float = 125.0) -> float:
    """
    Computes a composite continuous health index (0 to 100%).
    Combines Remaining Useful Life trajectory (70% weight) with Anomaly Severity (30% weight).
    """
    rul_ratio = min(1.0, max(0.0, predicted_rul / max_nominal_rul))
    health_from_rul = rul_ratio * 100.0
    
    # Anomaly penalty: higher anomaly reduces health score
    anomaly_penalty = (anomaly_score ** 1.3) * 35.0
    health = max(0.0, min(100.0, health_from_rul - anomaly_penalty))
    return round(health, 1)

def classify_risk(predicted_rul: float, anomaly_score: float) -> str:
    """
    Risk Classification thresholds:
    - CRITICAL: RUL <= 25 cycles OR (RUL <= 40 and anomaly_score > 0.8)
    - HIGH: 25 < RUL <= 50 cycles OR anomaly_score > 0.75
    - MEDIUM: 50 < RUL <= 80 cycles OR anomaly_score > 0.55
    - LOW: 80 < RUL <= 110 cycles
    - HEALTHY: RUL > 110 cycles with normal anomaly score
    """
    if predicted_rul <= 25 or (predicted_rul <= 40 and anomaly_score > 0.8):
        return "CRITICAL"
    elif predicted_rul <= 50 or anomaly_score > 0.75:
        return "HIGH"
    elif predicted_rul <= 80 or anomaly_score > 0.55:
        return "MEDIUM"
    elif predicted_rul <= 110:
        return "LOW"
    else:
        return "HEALTHY"

def compute_priority_score(
    predicted_rul: float,
    anomaly_score: float,
    risk_level: str,
    criticality_multiplier: float = 1.0
) -> float:
    """
    Computes a deterministic, transparent maintenance priority index (0 to 100).
    Higher priority indicates immediate maintenance requirement.
    """
    # 1. RUL Urgency factor: 0 when RUL >= 125, 60 when RUL <= 0
    rul_urgency = max(0.0, (125.0 - predicted_rul) / 125.0) * 60.0

    # 2. Anomaly severity factor (up to 30 points)
    anomaly_points = anomaly_score * 30.0

    # 3. Base risk bump
    risk_bumps = {
        "CRITICAL": 10.0,
        "HIGH": 6.0,
        "MEDIUM": 3.0,
        "LOW": 1.0,
        "HEALTHY": 0.0
    }
    bump = risk_bumps.get(risk_level, 0.0)

    raw_priority = (rul_urgency + anomaly_points + bump) * criticality_multiplier
    return round(min(100.0, max(0.0, raw_priority)), 2)

def estimate_downtime_cost(
    risk_level: str,
    predicted_rul: float,
    hourly_rate: float = DEFAULT_HOURLY_DOWNTIME_COST
) -> float:
    """
    Calculates expected failure downtime cost impact:
    Unplanned failure in flight or gate grounding incurs 8-24 hours of downtime
    plus logistics, engine swapping, and passenger re-accommodation.
    Planned proactive maintenance only incurs standard scheduled inspection downtime (3-5 hours).
    """
    if risk_level == "CRITICAL":
        expected_unplanned_hours = 22.0
    elif risk_level == "HIGH":
        expected_unplanned_hours = 14.0
    elif risk_level == "MEDIUM":
        expected_unplanned_hours = 7.0
    elif risk_level == "LOW":
        expected_unplanned_hours = 4.0
    else:
        expected_unplanned_hours = 1.5

    return round(expected_unplanned_hours * hourly_rate, 2)

