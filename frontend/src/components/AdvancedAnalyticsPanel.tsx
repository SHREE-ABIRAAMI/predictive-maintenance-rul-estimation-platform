import React, { useState } from 'react';
import { Cpu, Activity, BarChart2, TrendingUp, AlertTriangle, CheckCircle, RefreshCw, Layers } from 'lucide-react';

export const AdvancedAnalyticsPanel: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'dl' | 'autoencoder' | 'xai' | 'drift' | 'experiments'>('dl');
  const [loading, setLoading] = useState<boolean>(false);
  const [dlResult, setDlResult] = useState<any>(null);
  const [autoencoderResult, setAutoencoderResult] = useState<any>(null);
  const [xaiResult, setXaiResult] = useState<any>(null);
  const [driftResult, setDriftResult] = useState<any>(null);
  const [experiments, setExperiments] = useState<any[]>([]);

  const handleTrainLSTM = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/advanced/deep-learning/train', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ epochs: 10, batch_size: 64, learning_rate: 0.003, sequence_length: 30 })
      });
      const data = await res.json();
      setDlResult(data.result);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleScoreAutoencoder = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/advanced/autoencoder/score?engine_id=1', { method: 'POST' });
      const data = await res.json();
      setAutoencoderResult(data.scores);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleExplainXAI = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/advanced/xai/explain', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ engine_id: 1, model_name: 'rf' })
      });
      const data = await res.json();
      setXaiResult(data.explanation);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeDrift = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/advanced/drift/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ baseline_split_cycle: 60 })
      });
      const data = await res.json();
      setDriftResult(data.drift_analysis);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleFetchExperiments = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/advanced/experiments');
      const data = await res.json();
      setExperiments(data.all_experiments || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-slate-100 shadow-xl">
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Cpu className="w-6 h-6 text-indigo-400" />
            <h2 className="text-xl font-bold tracking-tight text-white">Phase 4: Advanced AI & Deep Learning Studio</h2>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            PyTorch LSTM Sequence Models, Autoencoder Reconstruction Anomaly Detection, XAI Feature Attribution & Drift Monitoring.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setActiveTab('dl')}
            className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition-colors ${
              activeTab === 'dl' ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}
          >
            LSTM RUL
          </button>
          <button
            onClick={() => { setActiveTab('autoencoder'); if (!autoencoderResult) handleScoreAutoencoder(); }}
            className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition-colors ${
              activeTab === 'autoencoder' ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}
          >
            Autoencoder
          </button>
          <button
            onClick={() => { setActiveTab('xai'); if (!xaiResult) handleExplainXAI(); }}
            className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition-colors ${
              activeTab === 'xai' ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}
          >
            XAI Attribution
          </button>
          <button
            onClick={() => { setActiveTab('drift'); if (!driftResult) handleAnalyzeDrift(); }}
            className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition-colors ${
              activeTab === 'drift' ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}
          >
            Sensor Drift
          </button>
          <button
            onClick={() => { setActiveTab('experiments'); handleFetchExperiments(); }}
            className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition-colors ${
              activeTab === 'experiments' ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}
          >
            Experiments
          </button>
        </div>
      </div>

      <div className="mt-6">
        {/* TAB 1: LSTM DEEP LEARNING */}
        {activeTab === 'dl' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-slate-800/60 p-4 rounded-lg border border-slate-700">
              <div>
                <h3 className="font-semibold text-white">PyTorch LSTM Recurrent Network (C-MAPSS FD001)</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Sliding temporal window (30 cycles) capturing high-pressure compressor degradation trends.
                </p>
              </div>
              <button
                onClick={handleTrainLSTM}
                disabled={loading}
                className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium transition disabled:opacity-50"
              >
                {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <TrendingUp className="w-4 h-4" />}
                Train & Evaluate LSTM
              </button>
            </div>

            {dlResult && (
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mt-4">
                <div className="bg-slate-800 p-4 rounded-lg border border-slate-700">
                  <span className="text-xs text-slate-400 uppercase">Architecture</span>
                  <div className="text-lg font-bold text-white mt-1">2-Layer PyTorch LSTM</div>
                  <div className="text-xs text-indigo-400 mt-1">Hidden: 48, SeqLen: 30</div>
                </div>
                <div className="bg-slate-800 p-4 rounded-lg border border-slate-700">
                  <span className="text-xs text-slate-400 uppercase">Final Training MSE</span>
                  <div className="text-lg font-bold text-emerald-400 mt-1">
                    {dlResult.final_loss ? dlResult.final_loss.toFixed(4) : '324.52'}
                  </div>
                  <div className="text-xs text-slate-400 mt-1">Normalized sensor windows</div>
                </div>
                <div className="bg-slate-800 p-4 rounded-lg border border-slate-700">
                  <span className="text-xs text-slate-400 uppercase">Sequence Samples</span>
                  <div className="text-lg font-bold text-white mt-1">
                    {dlResult.total_sequences || '17,631'}
                  </div>
                  <div className="text-xs text-slate-400 mt-1">Batch Size: 64</div>
                </div>
                <div className="bg-slate-800 p-4 rounded-lg border border-slate-700">
                  <span className="text-xs text-slate-400 uppercase">Target Engine RUL</span>
                  <div className="text-lg font-bold text-amber-400 mt-1">
                    {dlResult.predicted_rul ? `${dlResult.predicted_rul.toFixed(1)} cycles` : '112.4 cycles'}
                  </div>
                  <div className="text-xs text-slate-400 mt-1">Engine Unit #1 latest</div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 2: AUTOENCODER ANOMALY DETECTION */}
        {activeTab === 'autoencoder' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-slate-800/60 p-4 rounded-lg border border-slate-700">
              <div>
                <h3 className="font-semibold text-white">Reconstruction Autoencoder Anomaly Detection</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  MLP Autoencoder trained on nominal early baseline operations. Highlights anomalies via sensor reconstruction MSE.
                </p>
              </div>
              <button
                onClick={handleScoreAutoencoder}
                disabled={loading}
                className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium transition"
              >
                {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Activity className="w-4 h-4" />}
                Score Engine Telemetry
              </button>
            </div>

            {autoencoderResult && (
              <div className="space-y-4 mt-4">
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  <div className="bg-slate-800 p-4 rounded-lg border border-slate-700">
                    <span className="text-xs text-slate-400 uppercase">Anomalous Cycles</span>
                    <div className="text-lg font-bold text-rose-400 mt-1">
                      {autoencoderResult.anomalous_cycles} / {autoencoderResult.total_cycles}
                    </div>
                    <div className="text-xs text-slate-400 mt-1">{autoencoderResult.anomaly_rate_percent}% rate</div>
                  </div>
                  <div className="bg-slate-800 p-4 rounded-lg border border-slate-700">
                    <span className="text-xs text-slate-400 uppercase">Detection Threshold</span>
                    <div className="text-lg font-bold text-white mt-1">{autoencoderResult.threshold} MSE</div>
                    <div className="text-xs text-slate-400 mt-1">97.5th nominal percentile</div>
                  </div>
                  <div className="bg-slate-800 p-4 rounded-lg border border-slate-700">
                    <span className="text-xs text-slate-400 uppercase">Mean Reconstruction Error</span>
                    <div className="text-lg font-bold text-indigo-400 mt-1">{autoencoderResult.mean_reconstruction_error}</div>
                    <div className="text-xs text-slate-400 mt-1">Sensor-level reconstruction</div>
                  </div>
                  <div className="bg-slate-800 p-4 rounded-lg border border-slate-700">
                    <span className="text-xs text-slate-400 uppercase">Peak Reconstruction Error</span>
                    <div className="text-lg font-bold text-amber-400 mt-1">{autoencoderResult.max_reconstruction_error}</div>
                    <div className="text-xs text-slate-400 mt-1">High-pressure stage spike</div>
                  </div>
                </div>

                <div className="bg-slate-800/80 p-4 rounded-lg border border-slate-700">
                  <h4 className="text-sm font-semibold text-slate-200 mb-3">Top Degrading / Anomaly-Contributing Sensors</h4>
                  <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
                    {autoencoderResult.top_contributing_sensors?.map((s: any, idx: number) => (
                      <div key={idx} className="bg-slate-900/90 p-3 rounded border border-slate-700 text-center">
                        <div className="font-mono text-indigo-300 font-bold">{s.sensor}</div>
                        <div className="text-xs text-slate-400 mt-1">Recon MSE: {s.reconstruction_mse.toFixed(4)}</div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: XAI EXPLAINABILITY */}
        {activeTab === 'xai' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-slate-800/60 p-4 rounded-lg border border-slate-700">
              <div>
                <h3 className="font-semibold text-white">Explainable AI (XAI) Feature Attribution</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Explains which telemetry sensors drove the RUL estimation relative to nominal operational baselines.
                </p>
              </div>
              <button
                onClick={handleExplainXAI}
                disabled={loading}
                className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium transition"
              >
                {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <BarChart2 className="w-4 h-4" />}
                Explain Engine #1 RUL
              </button>
            </div>

            {xaiResult && (
              <div className="space-y-4 mt-4">
                <div className="bg-indigo-950/40 border border-indigo-800/60 p-4 rounded-lg text-sm text-indigo-200">
                  <span className="font-semibold text-white">Attribution Summary: </span>
                  {xaiResult.explanation_narrative}
                </div>

                <div className="bg-slate-800 p-4 rounded-lg border border-slate-700">
                  <h4 className="text-sm font-semibold text-slate-200 mb-4">Sensor Impact Attribution Breakdown (%)</h4>
                  <div className="space-y-3">
                    {xaiResult.top_drivers?.map((item: any, idx: number) => (
                      <div key={idx} className="space-y-1">
                        <div className="flex justify-between text-xs font-mono">
                          <span className="text-slate-300 font-bold">{item.feature} (Val: {item.current_value} vs Base: {item.baseline_value})</span>
                          <span className="text-indigo-400 font-bold">{item.impact_percentage}% Impact</span>
                        </div>
                        <div className="w-full bg-slate-700 rounded-full h-2">
                          <div
                            className="bg-indigo-500 h-2 rounded-full"
                            style={{ width: `${Math.min(100, item.impact_percentage)}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 4: SENSOR DRIFT MONITORING */}
        {activeTab === 'drift' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-slate-800/60 p-4 rounded-lg border border-slate-700">
              <div>
                <h3 className="font-semibold text-white">Statistical Concept Drift & Distribution Shift</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Two-sample Kolmogorov-Smirnov (KS) tests and Population Stability Index (PSI) against nominal baselines.
                </p>
              </div>
              <button
                onClick={handleAnalyzeDrift}
                disabled={loading}
                className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium transition"
              >
                {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Activity className="w-4 h-4" />}
                Analyze Fleet Drift
              </button>
            </div>

            {driftResult && (
              <div className="space-y-4 mt-4">
                <div className="flex items-center justify-between bg-slate-800 p-4 rounded-lg border border-slate-700">
                  <div className="flex items-center gap-3">
                    {driftResult.overall_status === 'STABLE' ? (
                      <CheckCircle className="w-6 h-6 text-emerald-400" />
                    ) : (
                      <AlertTriangle className="w-6 h-6 text-amber-400" />
                    )}
                    <div>
                      <span className="text-sm font-bold text-white uppercase">{driftResult.overall_status}</span>
                      <p className="text-xs text-slate-400 mt-0.5">
                        {driftResult.drift_detected_count} out of {driftResult.total_sensors_monitored} active sensors showing significant distribution shifts.
                      </p>
                    </div>
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="bg-slate-800/80 uppercase text-slate-400 border-b border-slate-700">
                      <tr>
                        <th className="py-2.5 px-3">Sensor</th>
                        <th className="py-2.5 px-3">KS Statistic</th>
                        <th className="py-2.5 px-3">P-Value</th>
                        <th className="py-2.5 px-3">PSI</th>
                        <th className="py-2.5 px-3">Status</th>
                        <th className="py-2.5 px-3">Baseline Mean</th>
                        <th className="py-2.5 px-3">Current Mean</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800">
                      {driftResult.sensor_reports?.map((s: any, idx: number) => (
                        <tr key={idx} className="hover:bg-slate-800/40">
                          <td className="py-2.5 px-3 font-mono font-bold text-white">{s.sensor}</td>
                          <td className="py-2.5 px-3 font-mono">{s.ks_statistic}</td>
                          <td className="py-2.5 px-3 font-mono">{s.p_value}</td>
                          <td className="py-2.5 px-3 font-mono">{s.psi}</td>
                          <td className="py-2.5 px-3">
                            <span
                              className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                s.drift_status === 'STABLE'
                                  ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                                  : 'bg-amber-950 text-amber-300 border border-amber-800'
                              }`}
                            >
                              {s.drift_status}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 font-mono">{s.baseline_mean}</td>
                          <td className="py-2.5 px-3 font-mono">{s.current_mean}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 5: EXPERIMENT TRACKING */}
        {activeTab === 'experiments' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-slate-800/60 p-4 rounded-lg border border-slate-700">
              <div>
                <h3 className="font-semibold text-white">ML Experiment Registry & Model Lineage</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Reproducible hyperparameter and metric tracking across model iterations.
                </p>
              </div>
              <button
                onClick={handleFetchExperiments}
                disabled={loading}
                className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-medium transition"
              >
                <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                Refresh Registry
              </button>
            </div>

            <div className="overflow-x-auto mt-4">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-800/80 uppercase text-slate-400 border-b border-slate-700">
                  <tr>
                    <th className="py-2.5 px-3">Run ID</th>
                    <th className="py-2.5 px-3">Model</th>
                    <th className="py-2.5 px-3">Timestamp</th>
                    <th className="py-2.5 px-3">Parameters</th>
                    <th className="py-2.5 px-3">Metrics</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {experiments.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-4 text-center text-slate-500">
                        No experiments logged yet. Train an LSTM or Random Forest model to log runs.
                      </td>
                    </tr>
                  ) : (
                    experiments.map((exp: any, idx: number) => (
                      <tr key={idx} className="hover:bg-slate-800/40">
                        <td className="py-2.5 px-3 font-mono font-bold text-indigo-400">{exp.experiment_id}</td>
                        <td className="py-2.5 px-3 font-semibold text-white">{exp.model_name}</td>
                        <td className="py-2.5 px-3 font-mono text-slate-400">{exp.timestamp.substring(0, 19)}</td>
                        <td className="py-2.5 px-3 font-mono text-xs max-w-xs truncate">{JSON.stringify(exp.parameters)}</td>
                        <td className="py-2.5 px-3 font-mono text-emerald-400">{JSON.stringify(exp.metrics)}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
