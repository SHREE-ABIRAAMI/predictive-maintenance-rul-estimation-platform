# PredictMaint – Predictive Maintenance & Remaining Useful Life (RUL) Estimation Platform

**PredictMaint** is an enterprise-grade AI/ML and Agentic predictive maintenance platform engineered to predict industrial turbofan engine degradation and Remaining Useful Life (RUL) using the **NASA C-MAPSS dataset (FD001)**.

---

## 🎯 Architecture & Completed Phase Delivery

The application is structured into seven fully integrated and demonstrable phases:

| Phase | Milestone | Capabilities Delivered |
|---|---|---|
| **Phase 1** | **Core Predictive Maintenance** | NASA C-MAPSS ingestion, Data Quality validation (flatlines, 3-sigma spikes, monotonic cycles), ML RUL regression (Random Forest, XGBoost), Isolation Forest anomaly detection, Engine Health Index, Maintenance Prioritization ($8,500/hr downtime model), and interactive React/Tailwind dashboard. |
| **Phase 2** | **Industrial GenAI & RAG** | Industrial Knowledge Base (HPC manuals, grounding SOPs, fault codes), semantic chunking with metadata retrieval, Maintenance Copilot with evidence citations, and industrial NLP entity extraction (Components, Sensors, Measurements, Procedures). |
| **Phase 3** | **Agentic AI & Multi-Agent** | LangGraph StateGraph with 6 autonomous agents (`DataQualityAgent`, `PredictiveAnalyticsAgent`, `DiagnosticAgent`, `KnowledgeRetrievalAgent`, `MaintenancePlanningAgent`, `SupervisorAgent`), conditional routing, and Human-in-the-Loop safety gate for engine grounding authorizations. |
| **Phase 4** | **Deep Learning & Explainability** | PyTorch 2-layer LSTM sequence model with sliding windows, Reconstruction Autoencoder anomaly detector, Explainable AI (XAI) feature attribution, Kolmogorov-Smirnov & PSI statistical drift monitoring, and ML experiment registry. |
| **Phase 5** | **Production Delivery** | Multi-stage Docker containerization, PostgreSQL with pgvector integration, GitHub Actions CI/CD pipeline, and comprehensive API documentation. |
| **Phase 6** | **Live Streaming, Alerts & Auto-Retrain** | Bidirectional WebSocket & SSE telemetry streaming, configurable threshold alerting rules with persistence and acknowledgement workflow, KS/PSI drift-triggered model retraining with RMSE promotion gate, and live Recharts streaming dashboard. |
| **Phase 7** | **Enterprise Security, RBAC & pgvector** | HS256 JWT authentication, role-based access control (`OPERATOR`, `RELIABILITY_ENGINEER`, `CHIEF_ENGINEER`) on HITL grounding sign-offs and retraining, compliance audit trail, and persistent PostgreSQL `pgvector` / SQLite RAG vector store. |

---

## 🚀 Quickstart Guide

### 1. Prerequisites
- Python 3.10+
- Node.js 18+ and npm
- Docker & Docker Compose (optional for containerized deployment)

### 2. Local Backend Setup
```bash
# Navigate to project directory
cd "/home/shree/Project 1/Predictive Maintenance and Remaining Useful Life Estimation Platform for Industrial Engines"

# Activate virtual environment
source .venv/bin/activate

# Start FastAPI backend
cd backend
PYTHONPATH=. uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
API documentation is available at: `http://localhost:8000/docs`

### 3. Local Frontend Setup
```bash
# In a new terminal window
cd "/home/shree/Project 1/Predictive Maintenance and Remaining Useful Life Estimation Platform for Industrial Engines/frontend"
npm install
npm run dev
```
Access the dashboard at: `http://localhost:5173`

### 4. Docker Deployment
```bash
docker-compose up --build -d
```

---

## 🧪 Automated Testing
Run the complete test suite covering all 5 phases:
```bash
cd backend
PYTHONPATH=. pytest tests/ -v
```

---

## ⚖️ Important Dataset Clarification
The platform is calibrated against the **NASA C-MAPSS Turbofan Engine Degradation Simulation Dataset** (FD001 Sea Level HPC wear). The data represents simulated run-to-failure degradation trajectories under controlled experimental conditions, clearly distinguished from live factory IoT telemetry.
