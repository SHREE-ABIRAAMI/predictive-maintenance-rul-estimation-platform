"""
Database Models for Engine Fleet, Telemetry Readings, Validation Reports,
Trained Models, Predictions, and Maintenance Prioritization.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class EngineModel(Base):
    __tablename__ = "engines"

    id = Column(Integer, primary_key=True, index=True)
    engine_id = Column(Integer, unique=True, index=True, nullable=False)
    fleet_name = Column(String, default="Commercial-Turbofan-Fleet-A")
    current_cycle = Column(Integer, default=1)
    max_cycles = Column(Integer, default=1)
    health_index = Column(Float, default=100.0)
    risk_level = Column(String, default="HEALTHY")
    criticality = Column(String, default="STANDARD")  # HIGH, STANDARD, LOW
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    telemetry = relationship("TelemetryRecord", back_populates="engine", cascade="all, delete-orphan")
    predictions = relationship("PredictionRecord", back_populates="engine", cascade="all, delete-orphan")
    priority = relationship("MaintenancePriorityRecord", back_populates="engine", uselist=False, cascade="all, delete-orphan")


class TelemetryRecord(Base):
    __tablename__ = "telemetry_records"

    id = Column(Integer, primary_key=True, index=True)
    engine_id = Column(Integer, ForeignKey("engines.engine_id"), index=True, nullable=False)
    cycle = Column(Integer, index=True, nullable=False)
    setting_1 = Column(Float, default=0.0)
    setting_2 = Column(Float, default=0.0)
    setting_3 = Column(Float, default=100.0)
    # Sensor values
    s1 = Column(Float, default=0.0)
    s2 = Column(Float, default=0.0)
    s3 = Column(Float, default=0.0)
    s4 = Column(Float, default=0.0)
    s5 = Column(Float, default=0.0)
    s6 = Column(Float, default=0.0)
    s7 = Column(Float, default=0.0)
    s8 = Column(Float, default=0.0)
    s9 = Column(Float, default=0.0)
    s10 = Column(Float, default=0.0)
    s11 = Column(Float, default=0.0)
    s12 = Column(Float, default=0.0)
    s13 = Column(Float, default=0.0)
    s14 = Column(Float, default=0.0)
    s15 = Column(Float, default=0.0)
    s16 = Column(Float, default=0.0)
    s17 = Column(Float, default=0.0)
    s18 = Column(Float, default=0.0)
    s19 = Column(Float, default=0.0)
    s20 = Column(Float, default=0.0)
    s21 = Column(Float, default=0.0)
    
    is_anomaly = Column(Boolean, default=False)
    anomaly_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    engine = relationship("EngineModel", back_populates="telemetry")


class ValidationReportRecord(Base):
    __tablename__ = "validation_reports"

    id = Column(Integer, primary_key=True, index=True)
    dataset_name = Column(String, nullable=False)
    total_records = Column(Integer, default=0)
    total_engines = Column(Integer, default=0)
    missing_count = Column(Integer, default=0)
    duplicate_count = Column(Integer, default=0)
    invalid_sequences = Column(Integer, default=0)
    flatline_sensors = Column(JSON, default=list)
    total_spikes = Column(Integer, default=0)
    is_passed = Column(Boolean, default=True)
    summary_text = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class MLModelRecord(Base):
    __tablename__ = "ml_models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    algorithm = Column(String, nullable=False)
    rmse = Column(Float, default=0.0)
    mae = Column(Float, default=0.0)
    nasa_score = Column(Float, default=0.0)
    artifact_path = Column(String, default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PredictionRecord(Base):
    __tablename__ = "prediction_records"

    id = Column(Integer, primary_key=True, index=True)
    engine_id = Column(Integer, ForeignKey("engines.engine_id"), index=True, nullable=False)
    cycle = Column(Integer, nullable=False)
    model_name = Column(String, default="RandomForest")
    predicted_rul = Column(Float, nullable=False)
    confidence_lower = Column(Float, default=0.0)
    confidence_upper = Column(Float, default=0.0)
    actual_rul = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    engine = relationship("EngineModel", back_populates="predictions")


class MaintenancePriorityRecord(Base):
    __tablename__ = "maintenance_priorities"

    id = Column(Integer, primary_key=True, index=True)
    engine_id = Column(Integer, ForeignKey("engines.engine_id"), unique=True, index=True, nullable=False)
    priority_rank = Column(Integer, default=1)
    priority_score = Column(Float, default=0.0)
    risk_level = Column(String, default="HEALTHY")
    predicted_rul = Column(Float, default=125.0)
    estimated_downtime_cost = Column(Float, default=0.0)
    urgency_reason = Column(Text, default="")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    engine = relationship("EngineModel", back_populates="priority")


class AlertRecord(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    engine_id = Column(Integer, index=True, nullable=False)
    cycle = Column(Integer, default=0)
    severity = Column(String, default="WARNING")  # CRITICAL, WARNING, INFO
    alert_type = Column(String, nullable=False)  # LOW_RUL, ANOMALY_SPIKE, LOW_HEALTH, SENSOR_DRIFT
    message = Column(Text, nullable=False)
    metric_value = Column(Float, default=0.0)
    threshold_value = Column(Float, default=0.0)
    acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(String, nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class RetrainJobRecord(Base):
    __tablename__ = "retrain_jobs"

    id = Column(Integer, primary_key=True, index=True)
    trigger_reason = Column(String, nullable=False)
    drift_status = Column(String, default="STABLE")
    drifted_sensors_count = Column(Integer, default=0)
    algorithm = Column(String, default="RandomForest")
    previous_rmse = Column(Float, nullable=True)
    new_rmse = Column(Float, nullable=True)
    promoted = Column(Boolean, default=False)
    status = Column(String, default="COMPLETED")  # COMPLETED, SKIPPED, FAILED
    details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)


class UserRecord(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String, nullable=False, default="OPERATOR")  # OPERATOR, RELIABILITY_ENGINEER, CHIEF_ENGINEER
    password_hash = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLogRecord(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_username = Column(String, index=True, nullable=False)
    actor_role = Column(String, nullable=False)
    action = Column(String, index=True, nullable=False)
    resource = Column(String, nullable=False)
    status = Column(String, default="SUCCESS")  # SUCCESS, DENIED
    details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)


class KnowledgeVectorRecord(Base):
    __tablename__ = "knowledge_vectors"

    id = Column(Integer, primary_key=True, index=True)
    chunk_id = Column(String, unique=True, index=True, nullable=False)
    doc_id = Column(String, index=True, nullable=False)
    title = Column(String, nullable=False)
    category = Column(String, default="general")
    file_path = Column(String, nullable=False)
    section = Column(String, default="")
    content = Column(Text, nullable=False)
    embedding = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)



