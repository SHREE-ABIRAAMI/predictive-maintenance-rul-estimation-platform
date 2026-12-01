"""
Multi-Agent Execution Tools.
Callable tool wrappers for the 6 agents, directly invoking Phase 1 & Phase 2 services.
"""

import os
from typing import Dict, Any, List, Tuple
from datetime import datetime
import pandas as pd

from app.services.dataset_loader import load_cmapss_data
from app.services.data_quality import validate_dataset
from app.services.ml_pipeline import RULModelPipeline
from app.services.anomaly_service import AnomalyDetector
from app.services.health_service import (
    compute_health_index, classify_risk, compute_priority_score, estimate_downtime_cost
)
from app.services.rag.rag_engine import rag_service
from app.services.nlp.nlp_service import nlp_service

DATA_PATH = os.path.abspath(
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "data", "raw", "train_FD001.txt")
)

# --- 1. Data Quality Tools ---

def tool_validate_sensor_data(engine_id: int) -> Dict[str, Any]:
    """Validates raw sensor telemetry for an engine and checks quality metrics."""
    df = load_cmapss_data(DATA_PATH)
    eng_df = df[df["engine_id"] == engine_id]
    if eng_df.empty:
        return {"is_passed": False, "error": f"Engine {engine_id} not found"}

    report = validate_dataset(eng_df, dataset_name=f"Engine #{engine_id} Telemetry")
    return {
        "is_passed": report.is_passed,
        "total_cycles": report.total_records,
        "missing_count": report.missing_values_count,
        "invalid_sequences": report.invalid_sequences_count,
        "flatline_sensors": report.flatline_sensors,
        "spikes_count": report.total_spikes_count,
        "summary": report.status_summary
    }

# --- 2. Predictive Analytics Tools ---

def tool_predict_rul_and_anomaly(engine_id: int, model_name: str = "RandomForest") -> Dict[str, Any]:
    """Executes trained ML model and Isolation Forest for RUL and anomaly scoring."""
    df = load_cmapss_data(DATA_PATH)
    eng_df = df[df["engine_id"] == engine_id].sort_values("cycle")
    if eng_df.empty:
        return {"error": f"Engine {engine_id} telemetry missing"}

    # Load or train RUL pipeline
    pipeline = RULModelPipeline(algorithm=model_name)
    try:
        pipeline = RULModelPipeline.load(f"{model_name.lower()}_rul.joblib")
    except Exception:
        pipeline.train(df)

    pred_rul, lower_ci, upper_ci = pipeline.predict(eng_df)

    # Anomaly scoring
    detector = AnomalyDetector()
    detector.load_or_fit_default()
    latest_row = eng_df.iloc[-1]
    is_anomaly, anomaly_score, deviating_sensors = detector.score_record(latest_row)

    return {
        "engine_id": engine_id,
        "current_cycle": int(latest_row["cycle"]),
        "predicted_rul": pred_rul,
        "confidence_interval": [lower_ci, upper_ci],
        "is_anomalous": is_anomaly,
        "anomaly_score": anomaly_score,
        "deviating_sensors": deviating_sensors,
        "model_used": model_name
    }

# --- 3. Diagnostic Tools ---

def tool_diagnose_failure_mode(deviating_sensors: List[str], anomaly_score: float) -> Dict[str, Any]:
    """Evaluates multi-sensor degradation signatures against turbofan physics failure modes."""
    # HPC Degradation signature: s2, s3, s4 rising (EGT margin degradation) and s7, s11 dropping
    hpc_sensors = {"s2", "s3", "s4", "s11", "s7"}
    bleed_sensors = {"s20", "s21", "s12"}
    bearing_sensors = {"s8", "s9", "s14"}

    dev_set = set(deviating_sensors)
    root_causes = []
    fault_code = "GEN-DEGRADATION"
    confidence = 0.50

    if dev_set.intersection(hpc_sensors):
        fault_code = "HPC-EGT-EXCEED-01"
        root_causes.append("Compressor rotor blade tip clearance erosion across stages 5-8")
        root_causes.append("Labyrinth seal degradation causing stage-to-stage backflow leakage")
        confidence += 0.35

    if dev_set.intersection(bleed_sensors):
        root_causes.append("Transient Bleed Valve (TBV) leakage or actuator solenoid sticking")
        confidence += 0.10

    if dev_set.intersection(bearing_sensors):
        root_causes.append("No. 4 carbon bearing ball fatigue and vibration harmonics")
        confidence += 0.10

    if not root_causes:
        root_causes.append("Nominal operational wear without acute component fault signature")

    return {
        "primary_fault_code": fault_code,
        "root_cause_candidates": root_causes,
        "diagnostic_confidence": min(0.98, confidence),
        "is_thermal_margin_involved": bool(dev_set.intersection({"s2", "s3", "s4"}))
    }

# --- 4. Knowledge Retrieval Tools ---

def tool_retrieve_maintenance_sop(query: str, fault_code: str) -> Dict[str, Any]:
    """Searches industrial knowledge base for manuals, SOPs, and fault codes."""
    if not rag_service.is_indexed:
        rag_service.build_index()

    search_query = f"{query} {fault_code}"
    results = rag_service.retrieve(search_query, top_k=2, min_similarity=0.03)

    citations = []
    sections = []
    top_sop = "SOP-ENG-OPS-109"
    for r in results:
        citations.append({
            "doc_id": r.chunk.doc_id,
            "title": r.chunk.title,
            "section": r.chunk.section,
            "similarity": r.similarity_score
        })
        sections.append(r.chunk.content[:200] + "...")
        if "SOP" in r.chunk.doc_id:
            top_sop = r.chunk.doc_id

    return {
        "top_sop_id": top_sop,
        "citations": citations,
        "relevant_sections": sections
    }

# --- 5. Maintenance Planning Tools ---

def tool_generate_maintenance_plan(
    engine_id: int,
    predicted_rul: float,
    anomaly_score: float,
    fault_code: str,
    top_sop: str
) -> Dict[str, Any]:
    """Combines predictions, criticality, and downtime cost into an actionable maintenance plan."""
    risk = classify_risk(predicted_rul, anomaly_score)
    p_score = compute_priority_score(predicted_rul, anomaly_score, risk)
    downtime_cost = estimate_downtime_cost(risk, predicted_rul)

    actions = []
    requires_approval = False
    action_type = "ROUTINE_INSPECTION"

    if risk in ["CRITICAL", "HIGH"] or predicted_rul <= 25:
        requires_approval = True
        action_type = "ENGINE_GROUNDING"
        actions.append(f"MANDATORY ACTION: Remove Engine #{engine_id} from scheduled flight revenue service.")
        actions.append("Execute Lockout/Tagout protocol (LOTO) on CB-701 & CB-704 per SOP-ENG-OPS-109.")
        actions.append("Perform dual-view flexible borescope inspection of HPC stages 5-9.")
        actions.append("Measure blade tip clearance with feeler gauges (limit: 0.045 inches).")
    elif risk == "MEDIUM":
        actions.append(f"Schedule borescope and compressor water wash within next 20 cycles for Engine #{engine_id}.")
        actions.append("Inspect transient bleed valve (TBV) actuation lines.")
    else:
        actions.append("Maintain standard scheduled inspection interval (every 100 cycles).")

    rationale = (
        f"Engine #{engine_id} evaluated with risk tier '{risk}' (Predicted RUL: {predicted_rul} cycles, "
        f"Anomaly Severity: {round(anomaly_score * 100, 1)}%, Priority Score: {p_score}/100). "
        f"Failure mode '{fault_code}' risks catastrophic compressor surge with estimated downtime exposure of ${downtime_cost:,.2f}."
    )

    return {
        "risk_level": risk,
        "priority_score": p_score,
        "estimated_downtime_cost": downtime_cost,
        "prescribed_actions": actions,
        "rationale": rationale,
        "requires_human_approval": requires_approval,
        "approval_action_type": action_type
    }

