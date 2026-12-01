"""
Phase 6: Real-Time Alerting & Threshold Rules Engine.
Evaluates live telemetry ticks, RUL predictions, anomaly spikes, and drift reports
to generate and persist actionable industrial alerts.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import AlertRecord


class AlertRuleConfig(BaseModel):
    low_rul_critical: float = Field(default=25.0, ge=0.0, le=200.0)
    low_rul_warning: float = Field(default=55.0, ge=0.0, le=200.0)
    anomaly_score_threshold: float = Field(default=0.70, ge=0.0, le=1.0)
    health_index_warning: float = Field(default=60.0, ge=0.0, le=100.0)
    drift_min_sensors: int = Field(default=2, ge=1, le=21)


class AlertingService:
    def __init__(self):
        self.rules = AlertRuleConfig()

    def get_rules(self) -> AlertRuleConfig:
        return self.rules

    def update_rules(self, new_rules: AlertRuleConfig) -> AlertRuleConfig:
        self.rules = new_rules
        return self.rules

    def evaluate_telemetry_event(
        self,
        engine_id: int,
        cycle: int,
        predicted_rul: float,
        health_index: float,
        anomaly_score: float,
        is_anomaly: bool,
        risk_level: str,
    ) -> List[Dict[str, Any]]:
        """Evaluates a streamed telemetry tick against active alert thresholds."""
        triggered: List[Dict[str, Any]] = []

        if predicted_rul <= self.rules.low_rul_critical:
            triggered.append({
                "engine_id": engine_id,
                "cycle": cycle,
                "severity": "CRITICAL",
                "alert_type": "LOW_RUL",
                "message": (
                    f"Engine #{engine_id} critical RUL breach at cycle {cycle}: "
                    f"{predicted_rul:.1f} cycles remaining (threshold <= {self.rules.low_rul_critical})."
                ),
                "metric_value": round(float(predicted_rul), 2),
                "threshold_value": self.rules.low_rul_critical,
            })
        elif predicted_rul <= self.rules.low_rul_warning:
            triggered.append({
                "engine_id": engine_id,
                "cycle": cycle,
                "severity": "WARNING",
                "alert_type": "LOW_RUL",
                "message": (
                    f"Engine #{engine_id} RUL degradation warning at cycle {cycle}: "
                    f"{predicted_rul:.1f} cycles remaining (threshold <= {self.rules.low_rul_warning})."
                ),
                "metric_value": round(float(predicted_rul), 2),
                "threshold_value": self.rules.low_rul_warning,
            })

        if is_anomaly or anomaly_score >= self.rules.anomaly_score_threshold:
            severity = "CRITICAL" if anomaly_score >= 0.85 or risk_level == "CRITICAL" else "WARNING"
            triggered.append({
                "engine_id": engine_id,
                "cycle": cycle,
                "severity": severity,
                "alert_type": "ANOMALY_SPIKE",
                "message": (
                    f"Engine #{engine_id} anomalous sensor signature at cycle {cycle} "
                    f"(anomaly score {anomaly_score:.2f} >= {self.rules.anomaly_score_threshold:.2f})."
                ),
                "metric_value": round(float(anomaly_score), 3),
                "threshold_value": self.rules.anomaly_score_threshold,
            })

        if health_index <= self.rules.health_index_warning and not any(
            a["alert_type"] == "LOW_RUL" for a in triggered
        ):
            triggered.append({
                "engine_id": engine_id,
                "cycle": cycle,
                "severity": "WARNING",
                "alert_type": "LOW_HEALTH",
                "message": (
                    f"Engine #{engine_id} Health Index dropped to {health_index:.1f} "
                    f"(threshold <= {self.rules.health_index_warning:.1f})."
                ),
                "metric_value": round(float(health_index), 2),
                "threshold_value": self.rules.health_index_warning,
            })

        return triggered

    def evaluate_drift_alerts(self, drift_report: Dict[str, Any], engine_id: int = 0) -> List[Dict[str, Any]]:
        """Generates drift alerts when statistical sensor distribution shift is detected."""
        drifted = int(drift_report.get("drift_detected_count", 0))
        if drifted < self.rules.drift_min_sensors:
            return []

        overall = drift_report.get("overall_status", "LOCALIZED_DRIFT_WARNING")
        severity = "CRITICAL" if overall == "FLEET_DRIFT_DETECTED" or drifted >= 3 else "WARNING"
        return [{
            "engine_id": engine_id,
            "cycle": 0,
            "severity": severity,
            "alert_type": "SENSOR_DRIFT",
            "message": (
                f"Statistical sensor drift detected across {drifted} active sensors "
                f"(status: {overall}). Automated model retraining recommended."
            ),
            "metric_value": float(drifted),
            "threshold_value": float(self.rules.drift_min_sensors),
        }]

    async def persist_alerts(self, db: AsyncSession, alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Persists newly triggered alerts (deduplicating identical active engine/type/cycle)."""
        saved: List[Dict[str, Any]] = []
        for item in alerts:
            existing = await db.execute(
                select(AlertRecord).where(
                    AlertRecord.engine_id == item["engine_id"],
                    AlertRecord.alert_type == item["alert_type"],
                    AlertRecord.cycle == item["cycle"],
                    AlertRecord.acknowledged == False,  # noqa: E712
                )
            )
            if existing.scalars().first():
                continue

            record = AlertRecord(
                engine_id=item["engine_id"],
                cycle=item["cycle"],
                severity=item["severity"],
                alert_type=item["alert_type"],
                message=item["message"],
                metric_value=item["metric_value"],
                threshold_value=item["threshold_value"],
                acknowledged=False,
            )
            db.add(record)
            await db.flush()
            saved.append(self._serialize(record))

        if saved:
            await db.commit()
        return saved

    async def list_alerts(
        self,
        db: AsyncSession,
        acknowledged: Optional[bool] = None,
        severity: Optional[str] = None,
        engine_id: Optional[int] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        query = select(AlertRecord).order_by(desc(AlertRecord.created_at), desc(AlertRecord.id)).limit(limit)
        if acknowledged is not None:
            query = query.where(AlertRecord.acknowledged == acknowledged)
        if severity:
            query = query.where(AlertRecord.severity == severity.upper())
        if engine_id is not None:
            query = query.where(AlertRecord.engine_id == engine_id)

        res = await db.execute(query)
        return [self._serialize(r) for r in res.scalars().all()]

    async def acknowledge_alert(
        self, db: AsyncSession, alert_id: int, acknowledged_by: str = "Reliability-Engineer"
    ) -> Optional[Dict[str, Any]]:
        res = await db.execute(select(AlertRecord).where(AlertRecord.id == alert_id))
        record = res.scalars().first()
        if not record:
            return None
        record.acknowledged = True
        record.acknowledged_by = acknowledged_by
        record.acknowledged_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await db.commit()
        await db.refresh(record)
        return self._serialize(record)

    @staticmethod
    def _serialize(record: AlertRecord) -> Dict[str, Any]:
        return {
            "id": record.id,
            "engine_id": record.engine_id,
            "cycle": record.cycle,
            "severity": record.severity,
            "alert_type": record.alert_type,
            "message": record.message,
            "metric_value": record.metric_value,
            "threshold_value": record.threshold_value,
            "acknowledged": record.acknowledged,
            "acknowledged_by": record.acknowledged_by,
            "acknowledged_at": record.acknowledged_at.isoformat() if record.acknowledged_at else None,
            "created_at": record.created_at.isoformat() if record.created_at else None,
        }


alerting_service = AlertingService()

