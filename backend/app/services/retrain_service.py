"""
Phase 6: Drift-Triggered Automated Retraining Pipeline.
Monitors Kolmogorov-Smirnov (KS) and Population Stability Index (PSI) sensor drift
and automatically retrains, evaluates, and promotes RUL models when thresholds breach.
"""

import os
from typing import Any, Dict, List, Optional
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import MLModelRecord, RetrainJobRecord
from app.services.alerting_service import alerting_service
from app.services.dataset_loader import generate_cmapss_fd001_synthetic, load_cmapss_data
from app.services.drift_monitoring import drift_service
from app.services.experiment_tracker import experiment_tracker
from app.services.ml_pipeline import RULModelPipeline


def _resolve_train_file() -> str:
    candidates = [
        os.path.join("data", "raw", "train_FD001.txt"),
        os.path.join("..", "data", "raw", "train_FD001.txt"),
        os.path.join("backend", "data", "raw", "train_FD001.txt"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    generate_cmapss_fd001_synthetic(output_dir=os.path.join("data", "raw"))
    return os.path.join("data", "raw", "train_FD001.txt")


class DriftRetrainService:
    async def check_and_retrain(
        self,
        db: AsyncSession,
        algorithm: str = "RandomForest",
        baseline_split_cycle: int = 60,
        min_drifted_sensors: int = 2,
        force: bool = False,
    ) -> Dict[str, Any]:
        """
        1. Runs statistical KS + PSI drift detection across early vs late operational cycles.
        2. Emits drift alerts if thresholds are breached.
        3. Triggers automated model retraining if drifted sensors >= min_drifted_sensors or force=True.
        4. Compares new RMSE against existing active model before promoting & logging experiment.
        """
        df = load_cmapss_data(_resolve_train_file())
        baseline_df = df[df["cycle"] <= baseline_split_cycle]
        current_df = df[df["cycle"] > baseline_split_cycle]

        if baseline_df.empty or current_df.empty:
            raise ValueError("Insufficient baseline/current cycles for drift evaluation.")

        drift_report = drift_service.analyze_sensor_drift(baseline_df, current_df)
        drifted_count = int(drift_report.get("drift_detected_count", 0))
        drift_status = drift_report.get("overall_status", "STABLE")

        # Emit drift alerts if threshold exceeded
        drift_alerts = alerting_service.evaluate_drift_alerts(drift_report)
        saved_alerts = await alerting_service.persist_alerts(db, drift_alerts)

        should_retrain = force or (drifted_count >= min_drifted_sensors)
        trigger_reason = "MANUAL_API" if force else "DRIFT_THRESHOLD_EXCEEDED"

        # Inspect previous active model RMSE if available
        previous_rmse: Optional[float] = None
        try:
            existing_pipe = RULModelPipeline.load(f"{algorithm.lower()}_rul.joblib")
            if existing_pipe.metrics and "rmse" in existing_pipe.metrics:
                previous_rmse = float(existing_pipe.metrics["rmse"])
        except FileNotFoundError:
            previous_rmse = None

        if not should_retrain:
            job = RetrainJobRecord(
                trigger_reason="DRIFT_CHECK_BELOW_THRESHOLD",
                drift_status=drift_status,
                drifted_sensors_count=drifted_count,
                algorithm=algorithm,
                previous_rmse=previous_rmse,
                new_rmse=None,
                promoted=False,
                status="SKIPPED",
                details={
                    "min_drifted_sensors": min_drifted_sensors,
                    "baseline_split_cycle": baseline_split_cycle,
                    "alerts_created": len(saved_alerts),
                },
            )
            db.add(job)
            await db.commit()
            await db.refresh(job)
            return {
                "triggered": False,
                "status": "SKIPPED",
                "trigger_reason": job.trigger_reason,
                "drift_report": drift_report,
                "alerts_created": saved_alerts,
                "job": self._serialize(job),
            }

        # Train candidate model
        pipeline = RULModelPipeline(algorithm=algorithm)
        metrics = pipeline.train(df)
        new_rmse = float(metrics["rmse"])

        # Promote if no prior baseline or within acceptable error tolerance
        promoted = previous_rmse is None or new_rmse <= (previous_rmse * 1.05)

        if promoted:
            res = await db.execute(
                select(MLModelRecord).where(MLModelRecord.name == f"{algorithm}_FD001_v1")
            )
            existing_rec = res.scalars().first()
            if existing_rec:
                existing_rec.rmse = new_rmse
                existing_rec.mae = float(metrics["mae"])
                existing_rec.nasa_score = float(metrics["nasa_score"])
                existing_rec.is_active = True
            else:
                db.add(
                    MLModelRecord(
                        name=f"{algorithm}_FD001_v1",
                        algorithm=algorithm,
                        rmse=new_rmse,
                        mae=float(metrics["mae"]),
                        nasa_score=float(metrics["nasa_score"]),
                        artifact_path=f"ml_artifacts/{algorithm.lower()}_rul.joblib",
                        is_active=True,
                    )
                )

        exp_entry = experiment_tracker.log_experiment(
            model_name=f"{algorithm}-AutoRetrain",
            parameters={
                "trigger": trigger_reason,
                "baseline_split_cycle": baseline_split_cycle,
                "drifted_sensors": drifted_count,
            },
            metrics=metrics,
            tags={"phase": "Phase6-AutoRetrain", "drift_status": drift_status},
        )

        job = RetrainJobRecord(
            trigger_reason=trigger_reason,
            drift_status=drift_status,
            drifted_sensors_count=drifted_count,
            algorithm=algorithm,
            previous_rmse=previous_rmse,
            new_rmse=new_rmse,
            promoted=promoted,
            status="COMPLETED",
            details={
                "metrics": metrics,
                "experiment_id": exp_entry["experiment_id"],
                "alerts_created": len(saved_alerts),
            },
        )
        db.add(job)
        await db.commit()
        await db.refresh(job)

        return {
            "triggered": True,
            "status": "COMPLETED",
            "trigger_reason": trigger_reason,
            "promoted": promoted,
            "previous_rmse": previous_rmse,
            "new_rmse": new_rmse,
            "metrics": metrics,
            "drift_report": drift_report,
            "alerts_created": saved_alerts,
            "experiment": exp_entry,
            "job": self._serialize(job),
        }

    async def get_history(self, db: AsyncSession, limit: int = 50) -> List[Dict[str, Any]]:
        res = await db.execute(
            select(RetrainJobRecord).order_by(desc(RetrainJobRecord.created_at), desc(RetrainJobRecord.id)).limit(limit)
        )
        return [self._serialize(j) for j in res.scalars().all()]

    @staticmethod
    def _serialize(job: RetrainJobRecord) -> Dict[str, Any]:
        return {
            "id": job.id,
            "trigger_reason": job.trigger_reason,
            "drift_status": job.drift_status,
            "drifted_sensors_count": job.drifted_sensors_count,
            "algorithm": job.algorithm,
            "previous_rmse": job.previous_rmse,
            "new_rmse": job.new_rmse,
            "promoted": job.promoted,
            "status": job.status,
            "details": job.details,
            "created_at": job.created_at.isoformat() if job.created_at else None,
        }


retrain_service = DriftRetrainService()

