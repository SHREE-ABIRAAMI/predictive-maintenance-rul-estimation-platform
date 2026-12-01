"""
Sensor-Stream Simulator Service.
Provides controlled replay of historical C-MAPSS engine runs in batches
to demonstrate streaming-style industrial IoT processing.
Maintains state per engine to simulate real-time degradation cycle by cycle.
"""

import os
from typing import Dict, List, Optional
import pandas as pd
from app.services.dataset_loader import load_cmapss_data

class StreamSimulator:
    def __init__(self, data_path: str = "data/raw/test_FD001.txt"):
        self.data_path = data_path
        self._df: Optional[pd.DataFrame] = None
        self._engine_current_idx: Dict[int, int] = {}
        self.is_loaded = False

    def load_dataset(self):
        candidates = [
            self.data_path,
            os.path.join("..", self.data_path),
            os.path.join("backend", self.data_path),
        ]
        resolved = next((p for p in candidates if os.path.exists(p)), None)
        if resolved is None:
            from app.services.dataset_loader import generate_cmapss_fd001_synthetic
            generate_cmapss_fd001_synthetic(output_dir=os.path.dirname(self.data_path) or "data/raw")
            resolved = self.data_path
        self.data_path = resolved
        self._df = load_cmapss_data(self.data_path)
        self.is_loaded = True
        # Initialize each engine at start cycle
        unique_engines = self._df["engine_id"].unique()
        for eid in unique_engines:
            self._engine_current_idx[int(eid)] = 0

    def get_available_engines(self) -> List[int]:
        if not self.is_loaded:
            self.load_dataset()
        return [int(e) for e in sorted(self._df["engine_id"].unique())]

    def reset_engine(self, engine_id: int):
        self._engine_current_idx[engine_id] = 0

    def step(self, engine_id: int, batch_size: int = 1) -> List[Dict]:
        """
        Advances the simulated telemetry stream for a specific engine by `batch_size` cycles.
        Returns the new batch of telemetry rows.
        """
        if not self.is_loaded:
            self.load_dataset()

        engine_data = self._df[self._df["engine_id"] == engine_id].sort_values("cycle")
        if engine_data.empty:
            return []

        curr_idx = self._engine_current_idx.get(engine_id, 0)
        total_len = len(engine_data)

        if curr_idx >= total_len:
            # Reached end of recorded simulation trajectory
            return []

        next_idx = min(total_len, curr_idx + batch_size)
        batch_slice = engine_data.iloc[curr_idx:next_idx]
        self._engine_current_idx[engine_id] = next_idx

        return batch_slice.to_dict(orient="records")

    def get_streamed_history(self, engine_id: int) -> pd.DataFrame:
        """Returns all simulated telemetry rows emitted so far for the given engine."""
        if not self.is_loaded:
            self.load_dataset()
        engine_data = self._df[self._df["engine_id"] == engine_id].sort_values("cycle")
        curr_idx = self._engine_current_idx.get(engine_id, 0)
        if curr_idx <= 0:
            return engine_data.iloc[:0].copy()
        return engine_data.iloc[:curr_idx].copy()

    def get_progress(self, engine_id: int) -> Dict[str, int]:
        if not self.is_loaded:
            self.load_dataset()
        engine_data = self._df[self._df["engine_id"] == engine_id]
        total = len(engine_data)
        curr = self._engine_current_idx.get(engine_id, 0)
        return {
            "engine_id": engine_id,
            "current_cycle_index": curr,
            "total_cycles": total,
            "is_completed": curr >= total
        }

# Global singleton simulator
simulator = StreamSimulator()

