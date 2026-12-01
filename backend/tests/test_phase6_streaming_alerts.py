import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

from app.database import init_db
from app.main import app
from app.services.alerting_service import AlertRuleConfig, alerting_service


@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_phase6_db():
    await init_db()


def test_alert_rule_evaluation():
    alerting_service.update_rules(AlertRuleConfig())
    alerts = alerting_service.evaluate_telemetry_event(
        engine_id=7,
        cycle=180,
        predicted_rul=18.5,
        health_index=24.0,
        anomaly_score=0.88,
        is_anomaly=True,
        risk_level="CRITICAL",
    )
    types = {a["alert_type"] for a in alerts}
    assert "LOW_RUL" in types
    assert "ANOMALY_SPIKE" in types
    assert any(a["severity"] == "CRITICAL" for a in alerts)


def test_websocket_live_stream_connection():
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/stream/ws/1") as ws:
            welcome = ws.receive_json()
            assert welcome["type"] == "connected"
            assert welcome["channel"] == "1"

            ws.send_json({"action": "ping"})
            assert ws.receive_json()["type"] == "pong"

            ws.send_json({"action": "step", "engine_id": 1, "step_size": 2})
            tick = ws.receive_json()
            assert tick["type"] == "telemetry_tick"
            assert tick["engine_id"] == 1
            assert "prediction" in tick
            assert "predicted_rul" in tick["prediction"]


@pytest.mark.asyncio
async def test_phase6_streaming_alerts_and_drift_retrain_api():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Inspect and temporarily tighten alert rules so live tick triggers an alert
        res = await client.get("/api/v1/alerts/rules")
        assert res.status_code == 200
        original_rules = res.json()

        res = await client.put(
            "/api/v1/alerts/rules",
            json={
                **original_rules,
                "low_rul_warning": 150.0,
                "low_rul_critical": 125.0,
            },
        )
        assert res.status_code == 200

        # 2. Trigger live stream tick
        res = await client.post(
            "/api/v1/stream/tick",
            json={"engine_id": 1, "step_size": 3, "loop": True},
        )
        assert res.status_code == 200
        tick = res.json()
        assert tick["type"] == "telemetry_tick"
        assert tick["cycle"] >= 1
        assert len(tick["alerts_triggered"]) >= 1

        alert_id = tick["alerts_triggered"][0]["id"]

        # 3. Verify alerts listing and acknowledgement
        res = await client.get("/api/v1/alerts?acknowledged=false")
        assert res.status_code == 200
        assert res.json()["count"] >= 1

        res = await client.post(
            f"/api/v1/alerts/{alert_id}/acknowledge",
            json={"acknowledged_by": "PyTest-Engineer"},
        )
        assert res.status_code == 200
        assert res.json()["alert"]["acknowledged"] is True

        # Restore default alert rules
        await client.put("/api/v1/alerts/rules", json=original_rules)

        # 4. Verify SSE endpoint emits telemetry frames
        res = await client.get("/api/v1/stream/sse/1?steps=2&step_size=1&interval_ms=50")
        assert res.status_code == 200
        assert "data:" in res.text
        assert "telemetry_tick" in res.text

        # 5. Drift check below threshold skips retrain cleanly
        res = await client.post(
            "/api/v1/retrain/check-and-run",
            json={
                "algorithm": "RandomForest",
                "baseline_split_cycle": 60,
                "min_drifted_sensors": 21,
                "force": False,
            },
        )
        assert res.status_code == 200
        skip_res = res.json()
        assert skip_res["triggered"] is False
        assert skip_res["status"] == "SKIPPED"

        # 6. Drift-triggered automated retrain runs and logs history
        res = await client.post(
            "/api/v1/retrain/check-and-run",
            json={
                "algorithm": "RandomForest",
                "baseline_split_cycle": 60,
                "min_drifted_sensors": 2,
                "force": False,
            },
        )
        assert res.status_code == 200
        retrain_res = res.json()
        assert retrain_res["triggered"] is True
        assert retrain_res["status"] == "COMPLETED"
        assert retrain_res["new_rmse"] > 0

        res = await client.get("/api/v1/retrain/history")
        assert res.status_code == 200
        assert res.json()["count"] >= 2

