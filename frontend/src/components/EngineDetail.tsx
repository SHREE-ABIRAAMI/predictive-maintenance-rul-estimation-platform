import React, { useState } from 'react';
import { TelemetryPoint, PredictionData } from '../types';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { Activity, Thermometer, Gauge, Zap, AlertCircle } from 'lucide-react';

interface EngineDetailProps {
  engineId: number;
  telemetry: TelemetryPoint[];
  prediction: PredictionData | null;
  onRunPrediction: (engineId: number) => void;
  isLoadingPrediction: boolean;
}

export const EngineDetail: React.FC<EngineDetailProps> = ({
  engineId,
  telemetry,
  prediction,
  onRunPrediction,
  isLoadingPrediction,
}) => {
  const [selectedSensorGroup, setSelectedSensorGroup] = useState<'thermal' | 'pressure' | 'speed'>('thermal');

  // Sensor definitions with units
  const sensorConfigs = {
    thermal: [
      { key: 's2', label: 's2: LPC Outlet Temp (°R)', stroke: '#38bdf8' },
      { key: 's3', label: 's3: HPC Outlet Temp (°R)', stroke: '#f59e0b' },
      { key: 's4', label: 's4: LPT Outlet Temp (°R)', stroke: '#ef4444' },
    ],
    pressure: [
      { key: 's7', label: 's7: Total HPC Outlet Pres (psia)', stroke: '#10b981' },
      { key: 's11', label: 's11: Static HPC Outlet Pres (psia)', stroke: '#8b5cf6' },
      { key: 's12', label: 's12: Fuel Flow / Ps30 Ratio', stroke: '#ec4899' },
    ],
    speed: [
      { key: 's8', label: 's8: Fan Speed (rpm)', stroke: '#06b6d4' },
      { key: 's9', label: 's9: Core Speed (rpm)', stroke: '#eab308' },
      { key: 's14', label: 's14: Corrected Core Speed', stroke: '#f97316' },
    ],
  };

  const currentConfigs = sensorConfigs[selectedSensorGroup];

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-5">
      {/* Engine Header & Quick Controls */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center space-x-3">
            <span className="font-mono text-xl font-bold text-white">Engine #{engineId}</span>
            {prediction && (
              <span
                className={`text-xs px-2.5 py-0.5 rounded-full font-semibold border ${
                  prediction.risk_level === 'CRITICAL'
                    ? 'bg-rose-500/10 text-rose-400 border-rose-500/30'
                    : prediction.risk_level === 'HIGH'
                    ? 'bg-amber-500/10 text-amber-400 border-amber-500/30'
                    : 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                }`}
              >
                {prediction.risk_level}
              </span>
            )}
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Recorded History: {telemetry.length} cycles | Turbofan Sea Level HPC Degradation
          </p>
        </div>

        <button
          onClick={() => onRunPrediction(engineId)}
          disabled={isLoadingPrediction}
          className="flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-semibold bg-cyan-600 hover:bg-cyan-500 text-white transition-colors shadow-md shadow-cyan-600/20 disabled:opacity-50"
        >
          <Activity className={`w-4 h-4 ${isLoadingPrediction ? 'animate-spin' : ''}`} />
          <span>{isLoadingPrediction ? 'Inferring RUL...' : 'Calculate RUL & Anomaly'}</span>
        </button>
      </div>

      {/* Prediction & Diagnostics Stat Row */}
      {prediction && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 bg-slate-950/40 p-4 rounded-xl border border-slate-800/80">
          <div>
            <span className="text-xs text-slate-400">Predicted RUL</span>
            <div className="mt-1 flex items-baseline space-x-1.5">
              <span className="font-mono text-2xl font-bold text-cyan-400">
                {prediction.predicted_rul}
              </span>
              <span className="text-xs text-slate-400">cycles</span>
            </div>
            <p className="text-[11px] text-slate-400">
              CI: [{prediction.confidence_lower} - {prediction.confidence_upper}]
            </p>
          </div>

          <div>
            <span className="text-xs text-slate-400">Health Index</span>
            <div className="mt-1 flex items-baseline space-x-1">
              <span className="font-mono text-2xl font-bold text-emerald-400">
                {prediction.health_index}%
              </span>
            </div>
            <p className="text-[11px] text-slate-400">Composite degradation</p>
          </div>

          <div>
            <span className="text-xs text-slate-400">Isolation Forest Score</span>
            <div className="mt-1 flex items-baseline space-x-1.5">
              <span
                className={`font-mono text-2xl font-bold ${
                  prediction.is_anomaly ? 'text-rose-400' : 'text-slate-200'
                }`}
              >
                {(prediction.anomaly_score * 100).toFixed(1)}%
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              {prediction.is_anomaly ? '⚠️ Abnormal Pattern' : 'Operating in nominal'}
            </p>
          </div>

          <div>
            <span className="text-xs text-slate-400">Model Used</span>
            <div className="mt-1">
              <span className="font-mono text-sm font-semibold text-slate-200">
                {prediction.model_name}
              </span>
            </div>
            <p className="text-[11px] text-slate-400">Target clipped at 125</p>
          </div>
        </div>
      )}

      {/* Sensor Group Selector */}
      <div className="flex items-center justify-between flex-wrap gap-2 pt-2">
        <span className="text-xs font-semibold text-slate-300 font-mono uppercase tracking-wider">
          Telemetry Trajectory Over Operational Cycles
        </span>
        <div className="flex items-center space-x-2 bg-slate-800/60 p-1 rounded-lg border border-slate-700/60">
          <button
            onClick={() => setSelectedSensorGroup('thermal')}
            className={`flex items-center space-x-1.5 px-3 py-1 rounded-md text-xs font-medium transition-colors ${
              selectedSensorGroup === 'thermal'
                ? 'bg-cyan-600 text-white'
                : 'text-slate-300 hover:text-white'
            }`}
          >
            <Thermometer className="w-3.5 h-3.5" />
            <span>Thermal (s2, s3, s4)</span>
          </button>
          <button
            onClick={() => setSelectedSensorGroup('pressure')}
            className={`flex items-center space-x-1.5 px-3 py-1 rounded-md text-xs font-medium transition-colors ${
              selectedSensorGroup === 'pressure'
                ? 'bg-cyan-600 text-white'
                : 'text-slate-300 hover:text-white'
            }`}
          >
            <Gauge className="w-3.5 h-3.5" />
            <span>Pressure (s7, s11, s12)</span>
          </button>
          <button
            onClick={() => setSelectedSensorGroup('speed')}
            className={`flex items-center space-x-1.5 px-3 py-1 rounded-md text-xs font-medium transition-colors ${
              selectedSensorGroup === 'speed'
                ? 'bg-cyan-600 text-white'
                : 'text-slate-300 hover:text-white'
            }`}
          >
            <Zap className="w-3.5 h-3.5" />
            <span>Rotor Speed (s8, s9, s14)</span>
          </button>
        </div>
      </div>

      {/* Sensor Trend Line Chart */}
      <div className="h-72 w-full pt-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={telemetry} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="cycle"
              stroke="#64748b"
              fontSize={11}
              tickFormatter={(v) => `Cyc ${v}`}
            />
            <YAxis stroke="#64748b" fontSize={11} domain={['auto', 'auto']} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#0f172a',
                borderColor: '#334155',
                borderRadius: '8px',
                fontSize: '12px',
              }}
            />
            <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
            {currentConfigs.map((cfg) => (
              <Line
                key={cfg.key}
                type="monotone"
                dataKey={cfg.key}
                name={cfg.label}
                stroke={cfg.stroke}
                dot={false}
                strokeWidth={1.8}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Anomaly contributing alert */}
      {prediction?.contributing_anomaly_sensors &&
        prediction.contributing_anomaly_sensors.length > 0 && (
          <div className="flex items-center space-x-2 text-xs bg-amber-500/10 border border-amber-500/20 text-amber-300 p-3 rounded-lg">
            <AlertCircle className="w-4 h-4 text-amber-400 shrink-0" />
            <span>
              <strong>Degradation Drift Detected:</strong> Sensors {prediction.contributing_anomaly_sensors.join(', ')} exceed 2.5σ baseline deviation, indicating accelerating component stress.
            </span>
          </div>
        )}
    </div>
  );
};

