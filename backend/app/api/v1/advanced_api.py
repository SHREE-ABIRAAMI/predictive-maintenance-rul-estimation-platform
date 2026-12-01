"""
Phase 4: Advanced Analytics REST API
Endpoints:
- POST /api/v1/advanced/deep-learning/train (Train LSTM Model)
- GET  /api/v1/advanced/deep-learning/evaluate (Compare LSTM vs RF vs XGBoost)
- POST /api/v1/advanced/autoencoder/train (Train Sensor Autoencoder)
- POST /api/v1/advanced/autoencoder/score (Score anomalies using Autoencoder reconstruction MSE)
- POST /api/v1/advanced/xai/explain (Explain RUL prediction & sensor attribution)
- POST /api/v1/advanced/drift/analyze (Detect statistical drift using KS test & PSI)
- GET  /api/v1/advanced/experiments (Get experiment tracking leaderboard)
"""

import os
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import pandas as pd

from app.services.deep_learning_service import lstm_pipeline
from app.services.autoencoder_service import autoencoder_service
from app.services.xai_service import xai_service
from app.services.drift_monitoring import drift_service
from app.services.experiment_tracker import experiment_tracker
from app.services.dataset_loader import load_cmapss_data, generate_cmapss_fd001_synthetic
from app.services.ml_pipeline import RULModelPipeline, rul_pipeline

router = APIRouter(prefix="/api/v1/advanced", tags=["Advanced Analytics & Deep Learning"])


def _resolve_data_file(filename: str) -> str:
    """Resolves C-MAPSS data file path across local dev and container working directories."""
    candidates = [
        os.path.join("data", "raw", filename),
        os.path.join("..", "data", "raw", filename),
        os.path.join("backend", "data", "raw", filename),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    generate_cmapss_fd001_synthetic(output_dir=os.path.join("data", "raw"))
    return os.path.join("data", "raw", filename)


def _filter_engine(df: pd.DataFrame, engine_id: int) -> pd.DataFrame:
    col = "engine_id" if "engine_id" in df.columns else "unit_number"
    return df[df[col] == engine_id]


def _normalize_model_name(name: str) -> str:
    lowered = name.strip().lower()
    if lowered in ("rf", "randomforest", "random_forest"):
        return "RandomForest"
    if lowered in ("xgb", "xgboost"):
        return "XGBoost"
    return name


class TrainDLRequest(BaseModel):
    epochs: int = 15
    batch_size: int = 64
    learning_rate: float = 0.003
    sequence_length: int = 30


class TrainAutoencoderRequest(BaseModel):
    epochs: int = 20
    batch_size: int = 64
    lr: float = 0.005


class XAIRequest(BaseModel):
    engine_id: int
    model_name: str = "rf"


class DriftRequest(BaseModel):
    baseline_split_cycle: int = 60
    target_engine_id: Optional[int] = None


@router.post("/deep-learning/train")
async def train_lstm(req: TrainDLRequest):
    try:
        df = load_cmapss_data(_resolve_data_file("train_FD001.txt"))
        result = lstm_pipeline.train(
            df=df,
            epochs=req.epochs,
            batch_size=req.batch_size,
            lr=req.learning_rate,
            sequence_length=req.sequence_length,
        )
        experiment_tracker.log_experiment(
            model_name="PyTorch-LSTM",
            parameters=req.model_dump(),
            metrics={
                "rmse": result.get("rmse", 0.0),
                "mae": result.get("mae", 0.0),
                "nasa_score": result.get("nasa_score", 0.0),
                "final_train_loss": result.get("final_loss", 0.0),
            },
            tags={"type": "Deep Learning"},
        )
        return {"status": "success", "result": result}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/deep-learning/evaluate")
async def evaluate_models():
    try:
        train_df = load_cmapss_data(_resolve_data_file("train_FD001.txt"))
        test_df = load_cmapss_data(_resolve_data_file("test_FD001.txt"))
        rul_path = _resolve_data_file("RUL_FD001.txt")
        with open(rul_path, "r") as f:
            rul_values = [float(line.strip()) for line in f if line.strip()]

        comparison = lstm_pipeline.compare_all_models(train_df, test_df, rul_values)
        return {"status": "success", "comparison": comparison}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/autoencoder/train")
async def train_autoencoder(req: TrainAutoencoderRequest):
    try:
        df = load_cmapss_data(_resolve_data_file("train_FD001.txt"))
        res = autoencoder_service.train(df=df, epochs=req.epochs, batch_size=req.batch_size, lr=req.lr)
        return {"status": "success", "result": res}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/autoencoder/score")
async def score_autoencoder(engine_id: int = 1):
    try:
        df = load_cmapss_data(_resolve_data_file("train_FD001.txt"))
        engine_df = _filter_engine(df, engine_id)
        if engine_df.empty:
            raise HTTPException(status_code=404, detail=f"Engine {engine_id} not found")
        if autoencoder_service.model is None:
            autoencoder_service.train(df=df, epochs=5, batch_size=64)
        scores = autoencoder_service.score_samples(engine_df)
        return {"status": "success", "engine_id": engine_id, "scores": scores}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/xai/explain")
async def explain_prediction(req: XAIRequest):
    try:
        df = load_cmapss_data(_resolve_data_file("train_FD001.txt"))
        engine_df = _filter_engine(df, req.engine_id)
        if engine_df.empty:
            raise HTTPException(status_code=404, detail=f"Engine {req.engine_id} not found")

        algo = _normalize_model_name(req.model_name)
        if rul_pipeline.model is None or rul_pipeline.algorithm.lower() != algo.lower():
            try:
                loaded = RULModelPipeline.load(f"{algo.lower()}_rul.joblib")
                rul_pipeline.algorithm = loaded.algorithm
                rul_pipeline.feature_cols = loaded.feature_cols
                rul_pipeline.metrics = loaded.metrics
                rul_pipeline.model = loaded.model
            except FileNotFoundError:
                rul_pipeline.algorithm = algo
                rul_pipeline.train(df)

        explanation = xai_service.explain_engine_prediction(engine_df, model_name=algo)
        return {"status": "success", "explanation": explanation}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/drift/analyze")
async def analyze_drift(req: DriftRequest):
    try:
        df = load_cmapss_data(_resolve_data_file("train_FD001.txt"))
        if req.target_engine_id is not None:
            engine_df = _filter_engine(df, req.target_engine_id)
            if engine_df.empty:
                raise HTTPException(status_code=404, detail=f"Engine {req.target_engine_id} not found")
            baseline_df = engine_df[engine_df["cycle"] <= req.baseline_split_cycle]
            current_df = engine_df[engine_df["cycle"] > req.baseline_split_cycle]
        else:
            baseline_df = df[df["cycle"] <= req.baseline_split_cycle]
            current_df = df[df["cycle"] > req.baseline_split_cycle]

        if baseline_df.empty or current_df.empty:
            raise HTTPException(status_code=400, detail="Insufficient records for drift split.")

        analysis = drift_service.analyze_sensor_drift(baseline_df, current_df)
        return {"status": "success", "drift_analysis": analysis}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/experiments")
async def get_experiments():
    return {
        "status": "success",
        "leaderboard": experiment_tracker.get_leaderboard(),
        "all_experiments": experiment_tracker.get_experiments(),
    }
