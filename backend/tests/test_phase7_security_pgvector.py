import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.database import init_db
from app.main import app
from app.services.agents.agent_schemas import (
    HumanApprovalRequest,
    MaintenanceAgentWorkflowState,
)
from app.services.agents.multi_agent_orchestrator import workflow_registry
from app.services.auth_service import auth_service


@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_phase7_db():
    await init_db()


@pytest.mark.asyncio
async def test_jwt_auth_rbac_and_audit_logs(monkeypatch):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Bad login returns 401
        res = await client.post(
            "/api/v1/auth/login",
            json={"username": "chief_engineer", "password": "wrong-password"},
        )
        assert res.status_code == 401

        # 2. Login as all 3 RBAC roles
        tokens = {}
        for username, password, expected_role in [
            ("operator", "PredictMaint!Ops2026", "OPERATOR"),
            ("reliability_eng", "PredictMaint!Eng2026", "RELIABILITY_ENGINEER"),
            ("chief_engineer", "PredictMaint!Chief2026", "CHIEF_ENGINEER"),
        ]:
            login_res = await client.post(
                "/api/v1/auth/login",
                json={"username": username, "password": password},
            )
            assert login_res.status_code == 200
            body = login_res.json()
            assert body["user"]["role"] == expected_role
            tokens[expected_role] = body["access_token"]

        # 3. Tampered JWT returns 401
        bad_token = tokens["OPERATOR"][:-4] + "xxxx"
        res = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {bad_token}"},
        )
        assert res.status_code == 401

        # 4. ENFORCE_AUTH=true rejects unauthenticated calls with 401
        monkeypatch.setenv("ENFORCE_AUTH", "true")
        res = await client.get("/api/v1/auth/audit-logs")
        assert res.status_code == 401
        monkeypatch.delenv("ENFORCE_AUTH", raising=False)

        # 5. Seed a pending HITL workflow requiring Chief Engineer approval
        wf_id = "WF-TEST-RBAC-001"
        workflow_registry[wf_id] = MaintenanceAgentWorkflowState(
            workflow_id=wf_id,
            engine_id=1,
            current_cycle=180,
            requires_human_approval=True,
            workflow_status="AWAITING_APPROVAL",
            approval_request=HumanApprovalRequest(
                action_id="APP-RBAC-1",
                engine_id=1,
                action_type="ENGINE_GROUNDING",
                rationale="Test RBAC gate",
                severity="CRITICAL",
                estimated_downtime_cost=85000.0,
            ),
        )

        # Operator cannot access audit logs, vector reindex, alert rule updates, or HITL approve
        op_headers = {"Authorization": f"Bearer {tokens['OPERATOR']}"}
        assert (await client.get("/api/v1/auth/audit-logs", headers=op_headers)).status_code == 403
        assert (await client.post("/api/v1/knowledge/reindex", headers=op_headers)).status_code == 403
        assert (
            await client.post(
                "/api/v1/agents/workflow/approve",
                headers=op_headers,
                json={"workflow_id": wf_id, "approved": True},
            )
        ).status_code == 403

        # Reliability Engineer can reindex & view audit logs, but CANNOT sign off HITL engine grounding
        eng_headers = {"Authorization": f"Bearer {tokens['RELIABILITY_ENGINEER']}"}
        assert (await client.post("/api/v1/knowledge/reindex", headers=eng_headers)).status_code == 200
        assert (await client.get("/api/v1/auth/audit-logs", headers=eng_headers)).status_code == 200
        assert (
            await client.post(
                "/api/v1/agents/workflow/approve",
                headers=eng_headers,
                json={"workflow_id": wf_id, "approved": True},
            )
        ).status_code == 403

        # Chief Engineer CAN approve HITL engine grounding and list users
        chief_headers = {"Authorization": f"Bearer {tokens['CHIEF_ENGINEER']}"}
        approve_res = await client.post(
            "/api/v1/agents/workflow/approve",
            headers=chief_headers,
            json={"workflow_id": wf_id, "approved": True, "comments": "Verified by Chief"},
        )
        assert approve_res.status_code == 200
        assert approve_res.json()["workflow_status"] == "COMPLETED"
        assert approve_res.json()["approval_request"]["approved_by"] == "Chief Maintenance Engineer"

        users_res = await client.get("/api/v1/auth/users", headers=chief_headers)
        assert users_res.status_code == 200
        assert len(users_res.json()["users"]) >= 3

        # 6. Verify audit trail recorded LOGIN, RBAC_ACCESS_DENIED, VECTOR_REINDEX, HITL_GROUNDING_DECISION
        audit_res = await client.get("/api/v1/auth/audit-logs?limit=50", headers=chief_headers)
        assert audit_res.status_code == 200
        actions = {row["action"] for row in audit_res.json()["audit_logs"]}
        assert "LOGIN" in actions
        assert "RBAC_ACCESS_DENIED" in actions
        assert "VECTOR_REINDEX" in actions
        assert "HITL_GROUNDING_DECISION" in actions


@pytest.mark.asyncio
async def test_pgvector_persistent_rag_store():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        login_res = await client.post(
            "/api/v1/auth/login",
            json={"username": "reliability_eng", "password": "PredictMaint!Eng2026"},
        )
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        reindex_res = await client.post("/api/v1/knowledge/reindex", headers=headers)
        assert reindex_res.status_code == 200
        body = reindex_res.json()
        assert body["status"] == "reindexed"
        assert body["indexed_chunks"] > 0
        assert body["embedding_dim"] == 256

        status_res = await client.get("/api/v1/knowledge/vector-status")
        assert status_res.status_code == 200
        assert status_res.json()["indexed_chunks"] == body["indexed_chunks"]

        search_res = await client.get(
            "/api/v1/knowledge/vector-search",
            params={"query": "HPC blade erosion grounding SOP", "top_k": 3},
        )
        assert search_res.status_code == 200
        search_data = search_res.json()
        assert search_data["count"] > 0
        assert "chunk" in search_data["results"][0]
        assert "similarity_score" in search_data["results"][0]

