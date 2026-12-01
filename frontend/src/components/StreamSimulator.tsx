import React, { useState } from 'react';
import { Play, RotateCcw, FastForward, Radio } from 'lucide-react';

interface StreamSimulatorProps {
  engineId: number;
  onStep: (engineId: number, stepSize: number) => Promise<any>;
  onReset: (engineId: number) => Promise<any>;
  onRefreshData: () => void;
}

export const StreamSimulator: React.FC<StreamSimulatorProps> = ({
  engineId,
  onStep,
  onReset,
  onRefreshData,
}) => {
  const [isSimulating, setIsSimulating] = useState(false);
  const [stepSize, setStepSize] = useState(5);
  const [lastMessage, setLastMessage] = useState<string>('Simulator idle. Ready to stream telemetry.');

  const handleStep = async (size: number) => {
    setIsSimulating(true);
    try {
      const res = await onStep(engineId, size);
      if (res.live_prediction) {
        setLastMessage(
          `Streamed +${res.advanced_records_count} cycles. Latest Cycle: ${res.latest_cycle} -> Updated RUL: ${res.live_prediction.predicted_rul}`
        );
      } else {
        setLastMessage(res.message || 'Stream step executed.');
      }
      onRefreshData();
    } catch (e: any) {
      setLastMessage(`Simulation error: ${e.message}`);
    } finally {
      setIsSimulating(false);
    }
  };

  const handleReset = async () => {
    try {
      await onReset(engineId);
      setLastMessage(`Simulator reset to initial baseline cycle for Engine ${engineId}.`);
      onRefreshData();
    } catch (e: any) {
      setLastMessage(`Reset error: ${e.message}`);
    }
  };

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Radio className="w-4 h-4 text-cyan-400 animate-pulse" />
          <h2 className="text-sm font-semibold text-white font-mono uppercase tracking-wider">
            Sensor Stream Simulator (C-MAPSS Replay)
          </h2>
        </div>
        <span className="text-xs text-slate-400 font-mono">Target: Engine #{engineId}</span>
      </div>

      <p className="text-xs text-slate-400">
        Replays historical flight cycles in batches to test online RUL trajectory updates, dynamic anomaly scoring, and real-time maintenance queue reprioritization.
      </p>

      {/* Control Buttons */}
      <div className="flex flex-wrap items-center gap-3">
        <button
          onClick={() => handleStep(1)}
          disabled={isSimulating}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700"
        >
          <Play className="w-3.5 h-3.5 text-emerald-400" />
          <span>Step +1 Cycle</span>
        </button>

        <button
          onClick={() => handleStep(stepSize)}
          disabled={isSimulating}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-cyan-600 hover:bg-cyan-500 text-white shadow-md shadow-cyan-600/20"
        >
          <FastForward className="w-3.5 h-3.5" />
          <span>Stream Batch (+{stepSize} Cycles)</span>
        </button>

        <div className="flex items-center space-x-2 text-xs text-slate-400 ml-auto">
          <span>Batch Size:</span>
          <select
            value={stepSize}
            onChange={(e) => setStepSize(Number(e.target.value))}
            className="bg-slate-800 border border-slate-700 rounded px-2 py-1 text-slate-200 text-xs"
          >
            <option value={2}>2 cycles</option>
            <option value={5}>5 cycles</option>
            <option value={10}>10 cycles</option>
            <option value={20}>20 cycles</option>
          </select>
        </div>

        <button
          onClick={handleReset}
          disabled={isSimulating}
          className="flex items-center space-x-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-400 hover:text-slate-200 hover:bg-slate-800"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Reset</span>
        </button>
      </div>

      {/* Status Output Box */}
      <div className="bg-slate-950/50 p-2.5 rounded-lg border border-slate-800/80 font-mono text-[11px] text-cyan-400 truncate">
        {lastMessage}
      </div>
    </div>
  );
};

