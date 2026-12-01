import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_health_and_advanced_api_endpoints():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Phase 5: Docker/Kubernetes healthcheck endpoint
        res = await client.get("/api/v1/health")
        assert res.status_code == 200
        assert res.json()["status"] == "healthy"

        # Phase 4: Autoencoder scoring endpoint
        res = await client.post("/api/v1/advanced/autoencoder/score?engine_id=1")
        assert res.status_code == 200
        ae_data = res.json()
        assert ae_data["status"] == "success"
        assert ae_data["engine_id"] == 1
        assert ae_data["scores"]["total_cycles"] > 0

        # Phase 4: XAI attribution endpoint
        res = await client.post(
            "/api/v1/advanced/xai/explain",
            json={"engine_id": 1, "model_name": "rf"},
        )
        assert res.status_code == 200
        xai_data = res.json()
        assert xai_data["status"] == "success"
        assert xai_data["explanation"]["engine_id"] == 1
        assert len(xai_data["explanation"]["top_drivers"]) == 5

        # Phase 4: Statistical drift monitoring endpoint
        res = await client.post(
            "/api/v1/advanced/drift/analyze",
            json={"baseline_split_cycle": 60},
        )
        assert res.status_code == 200
        drift_data = res.json()
        assert drift_data["status"] == "success"
        assert drift_data["drift_analysis"]["total_sensors_monitored"] > 0

        # Phase 4: PyTorch LSTM training endpoint (1 epoch for fast CI)
        res = await client.post(
            "/api/v1/advanced/deep-learning/train",
            json={"epochs": 1, "batch_size": 128, "learning_rate": 0.003, "sequence_length": 30},
        )
        assert res.status_code == 200
        dl_data = res.json()
        assert dl_data["status"] == "success"
        assert dl_data["result"]["algorithm"] == "PyTorch-LSTM"
        assert "final_loss" in dl_data["result"]
        assert "total_sequences" in dl_data["result"]

        # Phase 4: Model comparison endpoint
        res = await client.get("/api/v1/advanced/deep-learning/evaluate")
        assert res.status_code == 200
        eval_data = res.json()
        assert eval_data["status"] == "success"
        assert len(eval_data["comparison"]) >= 1

        # Phase 4: Experiments leaderboard endpoint
        res = await client.get("/api/v1/advanced/experiments")
        assert res.status_code == 200
        exp_data = res.json()
        assert exp_data["status"] == "success"
        assert len(exp_data["all_experiments"]) >= 1

