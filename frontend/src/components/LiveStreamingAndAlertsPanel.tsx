import React, { useEffect, useRef, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Bell,
  CheckCircle2,
  Pause,
  Play,
  Radio,
  RefreshCw,
  Sliders,
  Zap,
} from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';

interface LiveStreamingAndAlertsPanelProps {
  selectedEngineId: number;
  onRefreshFleet: () => void;
}

interface StreamTickPoint {
  cycle: number;
  predicted_rul: number;
  health_index: number;
  anomaly_score: number;
  s4: number;
}

export const LiveStreamingAndAlertsPanel: React.FC<LiveStreamingAndAlertsPanelProps> = ({
  selectedEngineId,
  onRefreshFleet,
}) => {
  const [wsConnected, setWsConnected] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [intervalMs, setIntervalMs] = useState(1000);
  const [stepSize, setStepSize] = useState(2);
  const [tickHistory, setTickHistory] = useState<StreamTickPoint[]>([]);
  const [latestTick, setLatestTick] = useState<any>(null);

  const [alerts, setAlerts] = useState<any[]>([]);
  const [retrainJobs, setRetrainJobs] = useState<any[]>([]);
  const [retrainStatus, setRetrainStatus] = useState<string | null>(null);
  const [isRetraining, setIsRetraining] = useState(false);

  const [rules, setRules] = useState({
    low_rul_critical: 25,
    low_rul_warning: 55,
    anomaly_score_threshold: 0.7,
    health_index_warning: 60,
    drift_min_sensors: 2,
  });
  const [showRules, setShowRules] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);

  const loadInitialState = async () => {
    try {
      const [alertsRes, rulesRes, historyRes] = await Promise.all([
        api.listAlerts(),
        api.getAlertRules(),
        api.getRetrainHistory(),
      ]);
      setAlerts(alertsRes.alerts || []);
      setRules(rulesRes);
      setRetrainJobs(historyRes.jobs || []);
    } catch (e) {
      console.error('Failed to load Phase 6 streaming state', e);
    }
  };

  useEffect(() => {
    loadInitialState();
  }, []);

  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/api/v1/stream/ws/${selectedEngineId}`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      setWsConnected(true);
    };

    ws.onclose = () => {
      setWsConnected(false);
      setIsStreaming(false);
    };

    ws.onerror = () => {
      setWsConnected(false);
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === 'telemetry_tick') {
          setLatestTick(msg);
          setTickHistory((prev) => [
            ...prev.slice(-39),
            {
              cycle: msg.cycle,
              predicted_rul: msg.prediction?.predicted_rul ?? 0,
              health_index: msg.prediction?.health_index ?? 0,
              anomaly_score: Number(((msg.prediction?.anomaly_score ?? 0) * 100).toFixed(1)),
              s4: msg.sensors?.s4 ?? 0,
            },
          ]);
          if (msg.alerts_triggered?.length) {
            setAlerts((prev) => [...msg.alerts_triggered, ...prev].slice(0, 100));
          }
        } else if (msg.type === 'alert' && msg.alert) {
          setAlerts((prev) => {
            if (prev.some((a) => a.id === msg.alert.id)) return prev;
            return [msg.alert, ...prev].slice(0, 100);
          });
        } else if (msg.type === 'alert_acknowledged' && msg.alert) {
          setAlerts((prev) =>
            prev.map((a) => (a.id === msg.alert.id ? msg.alert : a))
          );
        } else if (msg.type === 'retrain_event') {
          api.getRetrainHistory().then((r) => setRetrainJobs(r.jobs || []));
        } else if (msg.type === 'stream_started') {
          setIsStreaming(true);
        } else if (msg.type === 'stream_stopped') {
          setIsStreaming(false);
        }
      } catch (err) {
        console.error('Invalid WS message', err);
      }
    };

    setTickHistory([]);
    setLatestTick(null);

    return () => {
      ws.close();
    };
  }, [selectedEngineId]);

  const handleStartStream = () => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          action: 'start',
          engine_id: selectedEngineId,
          step_size: stepSize,
          interval_ms: intervalMs,
        })
      );
      setIsStreaming(true);
    }
  };

  const handleStopStream = () => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action: 'stop' }));
    }
    setIsStreaming(false);
  };

  const handleSingleTick = async () => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          action: 'step',
          engine_id: selectedEngineId,
          step_size: stepSize,
        })
      );
    } else {
      const tick = await api.streamTick(selectedEngineId, stepSize);
      setLatestTick(tick);
      if (tick.type === 'telemetry_tick') {
        setTickHistory((prev) => [
          ...prev.slice(-39),
          {
            cycle: tick.cycle,
            predicted_rul: tick.prediction?.predicted_rul ?? 0,
            health_index: tick.prediction?.health_index ?? 0,
            anomaly_score: Number(((tick.prediction?.anomaly_score ?? 0) * 100).toFixed(1)),
            s4: tick.sensors?.s4 ?? 0,
          },
        ]);
      }
      loadInitialState();
    }
    onRefreshFleet();
  };

  const handleAcknowledge = async (alertId: number) => {
    try {
      const res = await api.acknowledgeAlert(alertId);
      setAlerts((prev) => prev.map((a) => (a.id === alertId ? res.alert : a)));
    } catch (e) {
      console.error(e);
    }
  };

  const handleSaveRules = async () => {
    try {
      const res = await api.updateAlertRules(rules);
      setRules(res.rules);
      setShowRules(false);
    } catch (e) {
      console.error(e);
    }
  };

  const handleDriftRetrain = async () => {
    setIsRetraining(true);
    setRetrainStatus(null);
    try {
      const res = await api.triggerDriftRetrain({
        algorithm: 'RandomForest',
        baseline_split_cycle: 60,
        min_drifted_sensors: rules.drift_min_sensors,
      });
      setRetrainStatus(
        res.triggered
          ? `Retraining ${res.status}: new RMSE=${res.new_rmse} (prev=${res.previous_rmse ?? 'N/A'}), promoted=${res.promoted}`
          : `Drift check complete: ${res.drift_report?.drift_detected_count ?? 0} drifted sensors (below threshold).`
      );
      await loadInitialState();
      onRefreshFleet();
    } catch (e: any) {
      setRetrainStatus(`Retrain error: ${e.message}`);
    } finally {
      setIsRetraining(false);
    }
  };

  const unackCount = alerts.filter((a) => !a.acknowledged).length;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-slate-100 shadow-xl space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-2.5">
            <Radio className={`w-5 h-5 ${isStreaming ? 'text-emerald-400 animate-pulse' : 'text-cyan-400'}`} />
            <h2 className="text-xl font-bold tracking-tight text-white">
              Phase 6: Live Telemetry Streaming, Alerting & Drift Auto-Retrain
            </h2>
            <span
              className={`px-2 py-0.5 text-[11px] font-mono rounded-full border ${
                wsConnected
                  ? 'bg-emerald-950/70 text-emerald-300 border-emerald-700'
                  : 'bg-slate-800 text-slate-400 border-slate-700'
              }`}
            >
              {wsConnected ? (isStreaming ? 'WS STREAMING' : 'WS CONNECTED') : 'HTTP FALLBACK'}
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Real-time WebSocket telemetry ingestion for Engine #{selectedEngineId}, automated threshold alerting, and KS/PSI drift-triggered model retraining.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={stepSize}
            onChange={(e) => setStepSize(Number(e.target.value))}
            className="bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-200"
          >
            <option value={1}>+1 cycle</option>
            <option value={2}>+2 cycles</option>
            <option value={5}>+5 cycles</option>
          </select>

          <select
            value={intervalMs}
            onChange={(e) => setIntervalMs(Number(e.target.value))}
            className="bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-200"
          >
            <option value={500}>0.5s tick</option>
            <option value={1000}>1.0s tick</option>
            <option value={2000}>2.0s tick</option>
          </select>

          {!isStreaming ? (
            <button
              onClick={handleStartStream}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white"
            >
              <Play className="w-3.5 h-3.5" />
              Start Live Stream
            </button>
          ) : (
            <button
              onClick={handleStopStream}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-amber-600 hover:bg-amber-500 text-white"
            >
              <Pause className="w-3.5 h-3.5" />
              Pause Stream
            </button>
          )}

          <button
            onClick={handleSingleTick}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-cyan-600 hover:bg-cyan-500 text-white"
          >
            <Zap className="w-3.5 h-3.5" />
            Live Tick
          </button>

          <button
            onClick={() => setShowRules((v) => !v)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200"
          >
            <Sliders className="w-3.5 h-3.5" />
            Alert Rules
          </button>

          <button
            onClick={handleDriftRetrain}
            disabled={isRetraining}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRetraining ? 'animate-spin' : ''}`} />
            Drift Check & Retrain
          </button>
        </div>
      </div>

      {/* Inline Alert Rules Editor */}
      {showRules && (
        <div className="bg-slate-800/70 border border-slate-700 rounded-lg p-4 grid grid-cols-2 md:grid-cols-6 gap-3 items-end">
          <div>
            <label className="text-[11px] text-slate-400 block mb-1">Critical RUL &le;</label>
            <input
              type="number"
              value={rules.low_rul_critical}
              onChange={(e) => setRules({ ...rules, low_rul_critical: Number(e.target.value) })}
              className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-xs"
            />
          </div>
          <div>
            <label className="text-[11px] text-slate-400 block mb-1">Warning RUL &le;</label>
            <input
              type="number"
              value={rules.low_rul_warning}
              onChange={(e) => setRules({ ...rules, low_rul_warning: Number(e.target.value) })}
              className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-xs"
            />
          </div>
          <div>
            <label className="text-[11px] text-slate-400 block mb-1">Anomaly &ge;</label>
            <input
              type="number"
              step="0.05"
              value={rules.anomaly_score_threshold}
              onChange={(e) => setRules({ ...rules, anomaly_score_threshold: Number(e.target.value) })}
              className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-xs"
            />
          </div>
          <div>
            <label className="text-[11px] text-slate-400 block mb-1">Health Index &le;</label>
            <input
              type="number"
              value={rules.health_index_warning}
              onChange={(e) => setRules({ ...rules, health_index_warning: Number(e.target.value) })}
              className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-xs"
            />
          </div>
          <div>
            <label className="text-[11px] text-slate-400 block mb-1">Drift Sensors &ge;</label>
            <input
              type="number"
              value={rules.drift_min_sensors}
              onChange={(e) => setRules({ ...rules, drift_min_sensors: Number(e.target.value) })}
              className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-xs"
            />
          </div>
          <button
            onClick={handleSaveRules}
            className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-3 py-1.5 rounded"
          >
            Save Thresholds
          </button>
        </div>
      )}

      {retrainStatus && (
        <div className="bg-indigo-950/50 border border-indigo-700/60 rounded-lg px-4 py-2.5 text-xs font-mono text-indigo-200">
          {retrainStatus}
        </div>
      )}

      {/* Live Telemetry Metrics + Chart + Alerts Feed */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Live RUL & Health Trajectory */}
        <div className="lg:col-span-2 bg-slate-800/50 border border-slate-800 rounded-xl p-4 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-cyan-400" />
              <h3 className="text-sm font-semibold text-white">
                Real-Time Streamed RUL & Health Trajectory (Engine #{selectedEngineId})
              </h3>
            </div>
            {latestTick?.prediction && (
              <div className="flex items-center gap-3 text-xs font-mono">
                <span className="text-slate-400">Cycle: <strong className="text-white">{latestTick.cycle}</strong></span>
                <span className="text-cyan-400">RUL: <strong>{latestTick.prediction.predicted_rul}</strong></span>
                <span className="text-emerald-400">Health: <strong>{latestTick.prediction.health_index}</strong></span>
              </div>
            )}
          </div>

          <div className="h-56 w-full">
            {tickHistory.length === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-slate-500 border border-dashed border-slate-700 rounded-lg">
                Click &ldquo;Start Live Stream&rdquo; or &ldquo;Live Tick&rdquo; to stream live WebSocket telemetry.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={tickHistory}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="cycle" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      borderColor: '#334155',
                      fontSize: '12px',
                    }}
                  />
                  <Line type="monotone" dataKey="predicted_rul" name="Predicted RUL" stroke="#22d3ee" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="health_index" name="Health Index" stroke="#34d399" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="anomaly_score" name="Anomaly (%)" stroke="#f59e0b" strokeWidth={1.5} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Right: Active Alerts Feed */}
        <div className="bg-slate-800/50 border border-slate-800 rounded-xl p-4 flex flex-col max-h-80">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Bell className="w-4 h-4 text-amber-400" />
              <h3 className="text-sm font-semibold text-white">Live Alerts</h3>
            </div>
            <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-rose-950/70 text-rose-300 border border-rose-800">
              {unackCount} active
            </span>
          </div>

          <div className="flex-1 overflow-y-auto space-y-2 pr-1">
            {alerts.length === 0 ? (
              <div className="text-xs text-slate-500 text-center py-8">
                No alerts triggered yet.
              </div>
            ) : (
              alerts.map((alert) => (
                <div
                  key={alert.id}
                  className={`p-2.5 rounded-lg border text-xs ${
                    alert.acknowledged
                      ? 'bg-slate-900/40 border-slate-800 text-slate-500'
                      : alert.severity === 'CRITICAL'
                      ? 'bg-rose-950/40 border-rose-800/70 text-rose-200'
                      : 'bg-amber-950/40 border-amber-800/70 text-amber-200'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="font-mono font-bold flex items-center gap-1">
                      {alert.acknowledged ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                      ) : (
                        <AlertTriangle className="w-3.5 h-3.5" />
                      )}
                      {alert.severity} · {alert.alert_type}
                    </span>
                    {!alert.acknowledged && (
                      <button
                        onClick={() => handleAcknowledge(alert.id)}
                        className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-[10px]"
                      >
                        Acknowledge
                      </button>
                    )}
                  </div>
                  <p className="leading-snug">{alert.message}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Drift-Triggered Retrain Audit History */}
      {retrainJobs.length > 0 && (
        <div className="bg-slate-800/40 border border-slate-800 rounded-xl p-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
            Automated Drift-Triggered Retraining History
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 px-2">Job</th>
                  <th className="py-2 px-2">Trigger</th>
                  <th className="py-2 px-2">Drift Status</th>
                  <th className="py-2 px-2">Drifted Sensors</th>
                  <th className="py-2 px-2">Prev RMSE</th>
                  <th className="py-2 px-2">New RMSE</th>
                  <th className="py-2 px-2">Promoted</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {retrainJobs.slice(0, 5).map((job) => (
                  <tr key={job.id}>
                    <td className="py-2 px-2 font-mono text-indigo-300">#{job.id}</td>
                    <td className="py-2 px-2 font-mono">{job.trigger_reason}</td>
                    <td className="py-2 px-2">{job.drift_status}</td>
                    <td className="py-2 px-2 font-mono">{job.drifted_sensors_count}</td>
                    <td className="py-2 px-2 font-mono">{job.previous_rmse ?? '—'}</td>
                    <td className="py-2 px-2 font-mono text-emerald-400">{job.new_rmse ?? '—'}</td>
                    <td className="py-2 px-2">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          job.promoted
                            ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                            : 'bg-slate-800 text-slate-400'
                        }`}
                      >
                        {job.promoted ? 'PROMOTED' : job.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

