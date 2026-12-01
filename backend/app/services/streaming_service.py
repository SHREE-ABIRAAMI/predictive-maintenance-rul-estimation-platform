"""
Phase 6: Live Telemetry Streaming & WebSocket Broadcast Manager.
Processes live C-MAPSS replay ticks, runs online RUL & anomaly scoring,
evaluates threshold alerting rules, updates database state, and broadcasts
real-time frames to connected WebSocket clients.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from fastapi import WebSocket
import pandas as pd
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import (
    EngineModel,
    MaintenancePriorityRecord,
    PredictionRecord,
)
from app.services.alerting_service import alerting_service
from app.services.anomaly_service import AnomalyDetector
from app.services.dataset_loader import load_cmapss_data
from app.services.health_service import (
    classify_risk,
    compute_health_index,
    compute_priority_score,
    estimate_downtime_cost,
)
from app.services.ml_pipeline import RULModelPipeline
from app.services.retrain_service import _resolve_train_file
from app.services.simulator import simulator


class ConnectionManager:
    """Tracks connected WebSocket subscribers per engine channel (or 'all')."""

    def __init__(self):
        self.channels: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, channel: str = "all"):
        await websocket.accept()
        self.channels.setdefault(channel, set()).add(websocket)

    def disconnect(self, websocket: WebSocket, channel: str = "all"):
        if channel in self.channels:
            self.channels[channel].discard(websocket)
            if not self.channels[channel]:
                del self.channels[channel]

    async def broadcast(self, message: Dict[str, Any], engine_id: Optional[int] = None):
        targets: Set[WebSocket] = set(self.channels.get("all", set()))
        if engine_id is not None:
            targets.update(self.channels.get(str(engine_id), set()))

        stale: List[tuple] = []
        for ws in targets:
            try:
                await ws.send_json(message)
            except Exception:
                for ch, conns in self.channels.items():
                    if ws in conns:
                        stale.append((ch, ws))

        for ch, ws in stale:
            self.disconnect(ws, ch)


class LiveStreamingService:
    def __init__(self):
        self.manager = ConnectionManager()
        self._anomaly_detector = AnomalyDetector()
        self._rul_pipeline: Optional[RULModelPipeline] = None

    def _get_rul_pipeline(self, algorithm: str = "RandomForest") -> RULModelPipeline:
        if self._rul_pipeline is not None and self._rul_pipeline.algorithm.lower() == algorithm.lower():
            return self._rul_pipeline
        try:
            self._rul_pipeline = RULModelPipeline.load(f"{algorithm.lower()}_rul.joblib")
        except FileNotFoundError:
            train_df = load_cmapss_data(_resolve_train_file())
            pipe = RULModelPipeline(algorithm=algorithm)
            pipe.train(train_df)
            self._rul_pipeline = pipe
        return self._rul_pipeline

    async def process_tick(
        self,
        db: AsyncSession,
        engine_id: int = 1,
        step_size: int = 2,
        loop: bool = True,
        algorithm: str = "RandomForest",
    ) -> Dict[str, Any]:
        """
        Advances the telemetry stream, executes online ML RUL + Anomaly inference,
        evaluates alert rules, persists state & alerts, and broadcasts over WebSockets.
        """
        batch = simulator.step(engine_id, batch_size=step_size)
        if not batch and loop:
            simulator.reset_engine(engine_id)
            batch = simulator.step(engine_id, batch_size=step_size)

        progress = simulator.get_progress(engine_id)
        if not batch:
            return {
                "type": "stream_completed",
                "engine_id": engine_id,
                "progress": progress,
                "alerts_triggered": [],
            }

        history_df = simulator.get_streamed_history(engine_id)
        latest_row = history_df.iloc[-1]
        latest_cycle = int(latest_row["cycle"])

        pipeline = self._get_rul_pipeline(algorithm)
        pred_rul, conf_lower, conf_upper = pipeline.predict(history_df)

        is_anomaly, anomaly_score, contributing_sensors = self._anomaly_detector.score_record(latest_row)
        health_idx = compute_health_index(pred_rul, anomaly_score)
        risk = classify_risk(pred_rul, anomaly_score)

        crit_mult = 1.3 if engine_id in [1, 5, 9, 14] else 1.0
        p_score = compute_priority_score(pred_rul, anomaly_score, risk, crit_mult)
        downtime_cost = estimate_downtime_cost(risk, pred_rul)

        # Update or upsert EngineModel
        res = await db.execute(select(EngineModel).where(EngineModel.engine_id == engine_id))
        eng_rec = res.scalars().first()
        if eng_rec:
            await db.execute(
                update(EngineModel)
                .where(EngineModel.engine_id == engine_id)
                .values(
                    health_index=health_idx,
                    risk_level=risk,
                    current_cycle=latest_cycle,
                )
            )
        else:
            db.add(
                EngineModel(
                    engine_id=engine_id,
                    fleet_name="Commercial-Turbofan-Fleet-A",
                    current_cycle=latest_cycle,
                    max_cycles=progress["total_cycles"],
                    health_index=health_idx,
                    risk_level=risk,
                    criticality="HIGH" if engine_id in [1, 5, 9, 14] else "STANDARD",
                )
            )

        db.add(
            PredictionRecord(
                engine_id=engine_id,
                cycle=latest_cycle,
                model_name=pipeline.algorithm,
                predicted_rul=pred_rul,
                confidence_lower=conf_lower,
                confidence_upper=conf_upper,
            )
        )

        p_res = await db.execute(
            select(MaintenancePriorityRecord).where(MaintenancePriorityRecord.engine_id == engine_id)
        )
        p_rec = p_res.scalars().first()
        urgency = f"Live stream cycle {latest_cycle}: RUL {pred_rul}, anomaly {round(anomaly_score * 100, 1)}%."
        if p_rec:
            p_rec.priority_score = p_score
            p_rec.risk_level = risk
            p_rec.predicted_rul = pred_rul
            p_rec.estimated_downtime_cost = downtime_cost
            p_rec.urgency_reason = urgency
        else:
            db.add(
                MaintenancePriorityRecord(
                    engine_id=engine_id,
                    priority_rank=1,
                    priority_score=p_score,
                    risk_level=risk,
                    predicted_rul=pred_rul,
                    estimated_downtime_cost=downtime_cost,
                    urgency_reason=urgency,
                )
            )

        # Evaluate alerting rules & persist any newly triggered alerts
        raw_alerts = alerting_service.evaluate_telemetry_event(
            engine_id=engine_id,
            cycle=latest_cycle,
            predicted_rul=pred_rul,
            health_index=health_idx,
            anomaly_score=anomaly_score,
            is_anomaly=is_anomaly,
            risk_level=risk,
        )
        await db.commit()
        saved_alerts = await alerting_service.persist_alerts(db, raw_alerts)

        payload = {
            "type": "telemetry_tick",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "engine_id": engine_id,
            "cycle": latest_cycle,
            "advanced_records_count": len(batch),
            "progress": progress,
            "prediction": {
                "predicted_rul": pred_rul,
                "confidence_lower": conf_lower,
                "confidence_upper": conf_upper,
                "health_index": health_idx,
                "risk_level": risk,
                "anomaly_score": anomaly_score,
                "is_anomaly": is_anomaly,
                "contributing_anomaly_sensors": contributing_sensors,
            },
            "sensors": {
                "s2": round(float(latest_row["s2"]), 3),
                "s3": round(float(latest_row["s3"]), 3),
                "s4": round(float(latest_row["s4"]), 3),
                "s7": round(float(latest_row["s7"]), 3),
                "s11": round(float(latest_row["s11"]), 3),
                "s14": round(float(latest_row["s14"]), 3),
            },
            "alerts_triggered": saved_alerts,
        }

        await self.manager.broadcast(payload, engine_id=engine_id)
        for alert in saved_alerts:
            await self.manager.broadcast({"type": "alert", "alert": alert}, engine_id=engine_id)

        return payload


streaming_service = LiveStreamingService()

