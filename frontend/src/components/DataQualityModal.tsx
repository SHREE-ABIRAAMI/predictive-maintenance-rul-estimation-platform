import React from 'react';
import { DataQualityReport } from '../types';
import { CheckCircle2, XCircle, AlertCircle, X } from 'lucide-react';

interface DataQualityModalProps {
  report: DataQualityReport | null;
  onClose: () => void;
}

export const DataQualityModal: React.FC<DataQualityModalProps> = ({ report, onClose }) => {
  if (!report) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
      <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-3xl w-full max-h-[85vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Modal Header */}
        <div className="flex items-center justify-between p-4 border-b border-slate-800 bg-slate-900/80">
          <div className="flex items-center space-x-2">
            {report.is_passed ? (
              <CheckCircle2 className="w-5 h-5 text-emerald-400" />
            ) : (
              <XCircle className="w-5 h-5 text-rose-400" />
            )}
            <h3 className="font-mono font-bold text-white text-base">
              Data Quality Audit Report – {report.dataset_name}
            </h3>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Content */}
        <div className="p-5 overflow-y-auto space-y-4 text-xs">
          {/* Executive Summary */}
          <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
            <span className="font-semibold text-slate-300 font-mono uppercase block mb-1">
              Audit Verdict
            </span>
            <p className="text-slate-300 leading-relaxed">{report.status_summary}</p>
          </div>

          {/* Metric Badges */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2.5">
            <div className="p-3 bg-slate-950/40 rounded-lg border border-slate-800">
              <span className="text-slate-400 block">Total Records</span>
              <span className="font-mono font-bold text-white text-base">
                {report.total_records.toLocaleString()}
              </span>
            </div>
            <div className="p-3 bg-slate-950/40 rounded-lg border border-slate-800">
              <span className="text-slate-400 block">Engines Validated</span>
              <span className="font-mono font-bold text-white text-base">
                {report.total_engines}
              </span>
            </div>
            <div className="p-3 bg-slate-950/40 rounded-lg border border-slate-800">
              <span className="text-slate-400 block">Missing Values</span>
              <span className="font-mono font-bold text-emerald-400 text-base">
                {report.missing_values_count}
              </span>
            </div>
            <div className="p-3 bg-slate-950/40 rounded-lg border border-slate-800">
              <span className="text-slate-400 block">Flatlined Sensors</span>
              <span className="font-mono font-bold text-amber-400 text-base">
                {report.flatline_sensors.length}
              </span>
            </div>
          </div>

          {/* Constant Sensors Tagging */}
          <div>
            <span className="font-semibold text-slate-300 font-mono uppercase block mb-1.5">
              Detected Inactive / Constant Sensors (Zero Variance)
            </span>
            <div className="flex flex-wrap gap-1.5">
              {report.flatline_sensors.map((s) => (
                <span
                  key={s}
                  className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-slate-300 font-mono text-[11px]"
                >
                  {s} (Zero Variance)
                </span>
              ))}
            </div>
            <p className="text-slate-400 text-[11px] mt-1">
              These sensors will be automatically excluded during RUL feature selection to prevent noise.
            </p>
          </div>

          {/* Sensor Summary Table */}
          <div>
            <span className="font-semibold text-slate-300 font-mono uppercase block mb-2">
              Sensor Distribution Breakdown
            </span>
            <div className="max-h-48 overflow-y-auto border border-slate-800 rounded-lg">
              <table className="w-full text-left text-[11px]">
                <thead className="bg-slate-950/80 sticky top-0 border-b border-slate-800">
                  <tr className="text-slate-400 font-mono">
                    <th className="p-2">Sensor</th>
                    <th className="p-2">Mean</th>
                    <th className="p-2">Std</th>
                    <th className="p-2">Min - Max</th>
                    <th className="p-2">Spikes (&gt;3σ)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/40 font-mono">
                  {Object.entries(report.sensor_summaries).map(([sensorName, stats]) => (
                    <tr key={sensorName} className="hover:bg-slate-800/30">
                      <td className="p-2 font-bold text-slate-200">{sensorName}</td>
                      <td className="p-2 text-slate-400">{stats.mean}</td>
                      <td className="p-2 text-slate-400">{stats.std}</td>
                      <td className="p-2 text-slate-400">
                        {stats.min_val} – {stats.max_val}
                      </td>
                      <td className="p-2 text-slate-300">{stats.spike_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Modal Footer */}
        <div className="p-3 border-t border-slate-800 bg-slate-950 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200"
          >
            Close Report
          </button>
        </div>
      </div>
    </div>
  );
};

