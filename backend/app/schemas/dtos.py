"""
Pydantic API DTO Schemas for PredictMaint.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

# Engine Fleet Schemas
class EngineBase(BaseModel):
    engine_id: int
    fleet_name: str = "Commercial-Turbofan-Fleet-A"
    current_cycle: int
    max_cycles: int
    health_index: float
    risk_level: str
    criticality: str = "STANDARD"

class EngineResponse(EngineBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class FleetSummaryResponse(BaseModel):
    total_engines: int
    health_distribution: Dict[str, int]
    critical_engines_count: int
    high_risk_engines_count: int
    average_fleet_health: float
    average_predicted_rul: float
    total_estimated_downtime_risk: float

# Telemetry Schemas
class TelemetryItem(BaseModel):
    cycle: int
    setting_1: float
    setting_2: float
    setting_3: float
    s1: float
    s2: float
    s3: float
    s4: float
    s5: float
    s6: float
    s7: float
    s8: float
    s9: float
    s10: float
    s11: float
    s12: float
    s13: float
    s14: float
    s15: float
    s16: float
    s17: float
    s18: float
    s19: float
    s20: float
    s21: float
    is_anomaly: Optional[bool] = False
    anomaly_score: Optional[float] = 0.0

class IngestBatchRequest(BaseModel):
    engine_id: int
    records: List[TelemetryItem]

# Prediction Schemas
class PredictRULRequest(BaseModel):
    engine_id: int
    model_name: Optional[str] = "RandomForest"

class PredictionResponse(BaseModel):
    engine_id: int
    cycle: int
    predicted_rul: float
    confidence_lower: float
    confidence_upper: float
    model_name: str
    health_index: float
    risk_level: str
    anomaly_score: float
    is_anomaly: bool
    contributing_anomaly_sensors: List[str]

# Model Schemas
class TrainModelRequest(BaseModel):
    algorithm: str = Field(default="RandomForest", description="RandomForest or XGBoost")

class TrainModelResponse(BaseModel):
    name: str
    algorithm: str
    rmse: float
    mae: float
    nasa_score: float
    status: str

# Maintenance Priority Schema
class MaintenancePriorityResponse(BaseModel):
    rank: int
    engine_id: int
    priority_score: float
    risk_level: str
    predicted_rul: float
    estimated_downtime_cost: float
    urgency_reason: str
    current_cycle: int

class StreamStepRequest(BaseModel):
    step_size: int = Field(default=1, description="Number of cycles to advance in simulation")
    engine_id: Optional[int] = None

