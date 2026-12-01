import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.database import init_db

@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_db():
    await init_db()

@pytest.mark.asyncio
async def test_full_acceptance_workflow():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Step 1: Health check
        res = await client.get("/")
        assert res.status_code == 200
        assert res.json()["phase"] == 1

        # Step 2: Ingest & Validate C-MAPSS dataset
        res = await client.post("/api/v1/data/load-default")
        assert res.status_code == 200
        val_report = res.json()
        assert val_report["is_passed"] is True
        assert len(val_report["flatline_sensors"]) > 0

        # Step 3: Train ML Model
        res = await client.post("/api/v1/models/train", json={"algorithm": "RandomForest"})
        assert res.status_code == 200
        model_res = res.json()
        assert model_res["status"] == "TRAINED_AND_ACTIVE"
        assert model_res["rmse"] > 0

        # Step 4: List Models
        res = await client.get("/api/v1/models")
        assert res.status_code == 200
        models_list = res.json()
        assert len(models_list) >= 1

        # Step 5: Check Fleet Summary
        res = await client.get("/api/v1/fleet/summary")
        assert res.status_code == 200
        fleet = res.json()
        assert fleet["total_engines"] > 0

        # Step 6: Fetch Telemetry for Engine 1
        res = await client.get("/api/v1/engines/1/telemetry")
        assert res.status_code == 200
        telem = res.json()
        assert len(telem) > 0

        # Step 7: Predict RUL & Anomaly for Engine 1
        res = await client.post("/api/v1/predictions/rul", json={"engine_id": 1, "model_name": "RandomForest"})
        assert res.status_code == 200
        pred = res.json()
        assert pred["predicted_rul"] >= 0
        assert "health_index" in pred
        assert "risk_level" in pred

        # Step 8: Fetch Prioritized Maintenance Queue
        res = await client.get("/api/v1/maintenance/priorities")
        assert res.status_code == 200
        priorities = res.json()
        assert len(priorities) > 0
        # Check order: rank 1 must have highest priority score
        if len(priorities) >= 2:
            assert priorities[0]["priority_score"] >= priorities[1]["priority_score"]

        # Step 9: Replay Simulation Step
        res = await client.post("/api/v1/simulator/step", json={"engine_id": 1, "step_size": 2})
        assert res.status_code == 200
        sim_res = res.json()
        assert "progress" in sim_res

