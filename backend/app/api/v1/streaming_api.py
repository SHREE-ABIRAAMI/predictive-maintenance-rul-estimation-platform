"""
Phase 6: Real-Time Telemetry Streaming, Live Alerting & Drift-Triggered Retraining API.
"""

import asyncio
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal, get_db
from app.services.alerting_service import AlertRuleConfig, alerting_service
from app.services.auth_service import AuthenticatedUser, UserRole, auth_service, require_roles
from app.services.retrain_service import retrain_service
from app.services.streaming_service import streaming_service

streaming_router = APIRouter(prefix="/api/v1", tags=["Real-Time Streaming, Alerts & Auto-Retraining"])


class StreamTickRequest(BaseModel):
    engine_id: int = 1
    step_size: int = Field(default=2, ge=1, le=50)
    loop: bool = True
    algorithm: str = "RandomForest"


class AcknowledgeAlertRequest(BaseModel):
    acknowledged_by: str = "Reliability-Engineer"


class RetrainCheckRequest(BaseModel):
    algorithm: str = "RandomForest"
    baseline_split_cycle: int = Field(default=60, ge=10, le=200)
    min_drifted_sensors: int = Field(default=2, ge=1, le=21)
    force: bool = False


@streaming_router.post("/stream/tick")
async def trigger_stream_tick(req: StreamTickRequest, db: AsyncSession = Depends(get_db)):
    """Advances one live telemetry tick, evaluates alert rules, and broadcasts over WebSockets."""
    try:
        return await streaming_service.process_tick(
            db=db,
            engine_id=req.engine_id,
            step_size=req.step_size,
            loop=req.loop,
            algorithm=req.algorithm,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@streaming_router.get("/stream/sse/{engine_id}")
async def stream_sse(
    engine_id: int,
    steps: int = Query(default=5, ge=1, le=50),
    step_size: int = Query(default=2, ge=1, le=20),
    interval_ms: int = Query(default=250, ge=50, le=5000),
):
    """Server-Sent Events (SSE) stream delivering live telemetry frames and alerts."""

    async def event_generator():
        async with AsyncSessionLocal() as db:
            for _ in range(steps):
                payload = await streaming_service.process_tick(
                    db=db,
                    engine_id=engine_id,
                    step_size=step_size,
                    loop=True,
                )
                yield f"data: {json.dumps(payload)}\n\n"
                await asyncio.sleep(interval_ms / 1000.0)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@streaming_router.websocket("/stream/ws/{channel}")
async def stream_websocket(websocket: WebSocket, channel: str = "all"):
    """
    Bidirectional WebSocket channel for real-time telemetry frames and alert notifications.
    Client commands (JSON):
      - {"action": "step", "engine_id": 1, "step_size": 2}
      - {"action": "start", "engine_id": 1, "step_size": 2, "interval_ms": 1000}
      - {"action": "stop"}
      - {"action": "ping"}
    """
    await streaming_service.manager.connect(websocket, channel=channel)
    auto_task: Optional[asyncio.Task] = None

    async def _auto_stream(target_engine: int, step_size: int, interval_ms: int):
        try:
            while True:
                async with AsyncSessionLocal() as db:
                    await streaming_service.process_tick(
                        db=db,
                        engine_id=target_engine,
                        step_size=step_size,
                        loop=True,
                    )
                await asyncio.sleep(max(0.2, interval_ms / 1000.0))
        except asyncio.CancelledError:
            return

    try:
        default_engine = int(channel) if channel.isdigit() else 1
        await websocket.send_json({
            "type": "connected",
            "channel": channel,
            "default_engine_id": default_engine,
        })

        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                msg = {"action": raw.strip()}

            action = msg.get("action", "ping")
            target_engine = int(msg.get("engine_id", default_engine))
            step_size = max(1, min(50, int(msg.get("step_size", 2))))
            interval_ms = max(200, min(10000, int(msg.get("interval_ms", 1000))))

            if action == "ping":
                await websocket.send_json({"type": "pong"})
            elif action == "step":
                async with AsyncSessionLocal() as db:
                    await streaming_service.process_tick(
                        db=db,
                        engine_id=target_engine,
                        step_size=step_size,
                        loop=True,
                    )
            elif action == "start":
                if auto_task and not auto_task.done():
                    auto_task.cancel()
                auto_task = asyncio.create_task(_auto_stream(target_engine, step_size, interval_ms))
                await websocket.send_json({
                    "type": "stream_started",
                    "engine_id": target_engine,
                    "interval_ms": interval_ms,
                })
            elif action == "stop":
                if auto_task and not auto_task.done():
                    auto_task.cancel()
                    auto_task = None
                await websocket.send_json({"type": "stream_stopped"})
    except WebSocketDisconnect:
        pass
    finally:
        if auto_task and not auto_task.done():
            auto_task.cancel()
        streaming_service.manager.disconnect(websocket, channel=channel)


@streaming_router.get("/alerts")
async def get_alerts(
    acknowledged: Optional[bool] = None,
    severity: Optional[str] = None,
    engine_id: Optional[int] = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    """Returns active or historical alerts filtered by acknowledgement, severity, or engine."""
    alerts = await alerting_service.list_alerts(
        db=db, acknowledged=acknowledged, severity=severity, engine_id=engine_id, limit=limit
    )
    return {"alerts": alerts, "count": len(alerts)}


@streaming_router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: int, req: AcknowledgeAlertRequest, db: AsyncSession = Depends(get_db)
):
    updated = await alerting_service.acknowledge_alert(
        db=db, alert_id=alert_id, acknowledged_by=req.acknowledged_by
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")
    await streaming_service.manager.broadcast({"type": "alert_acknowledged", "alert": updated})
    return {"status": "acknowledged", "alert": updated}


@streaming_router.get("/alerts/rules")
async def get_alert_rules():
    return alerting_service.get_rules().model_dump()


@streaming_router.put("/alerts/rules")
async def update_alert_rules(
    rules: AlertRuleConfig,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(
        require_roles(UserRole.RELIABILITY_ENGINEER, UserRole.CHIEF_ENGINEER, UserRole.ADMIN)
    ),
):
    updated = alerting_service.update_rules(rules)
    await auth_service.record_audit(
        db=db,
        actor_username=current_user.username,
        actor_role=current_user.role.value,
        action="ALERT_RULES_UPDATE",
        resource="/api/v1/alerts/rules",
        audit_status="SUCCESS",
        details=updated.model_dump(),
    )
    return {"status": "updated", "rules": updated.model_dump()}


@streaming_router.post("/retrain/check-and-run")
async def check_drift_and_retrain(
    req: RetrainCheckRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(
        require_roles(UserRole.RELIABILITY_ENGINEER, UserRole.CHIEF_ENGINEER, UserRole.ADMIN)
    ),
):
    """Evaluates KS/PSI sensor drift and triggers automated RUL model retraining if breached."""
    try:
        result = await retrain_service.check_and_retrain(
            db=db,
            algorithm=req.algorithm,
            baseline_split_cycle=req.baseline_split_cycle,
            min_drifted_sensors=req.min_drifted_sensors,
            force=req.force,
        )
        await auth_service.record_audit(
            db=db,
            actor_username=current_user.username,
            actor_role=current_user.role.value,
            action="DRIFT_RETRAIN_CHECK",
            resource="/api/v1/retrain/check-and-run",
            audit_status="SUCCESS",
            details={"triggered": result.get("triggered"), "status": result.get("status")},
        )
        await streaming_service.manager.broadcast({"type": "retrain_event", "result": result})
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@streaming_router.get("/retrain/history")
async def get_retrain_history(
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    jobs = await retrain_service.get_history(db=db, limit=limit)
    return {"jobs": jobs, "count": len(jobs)}

