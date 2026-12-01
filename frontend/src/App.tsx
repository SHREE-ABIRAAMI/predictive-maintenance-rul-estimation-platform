import React, { useState, useEffect } from 'react';
import { api, getStoredUser } from './api/client';
import {
  FleetSummary,
  EngineItem,
  TelemetryPoint,
  PredictionData,
  PriorityItem,
  DataQualityReport,
} from './types';
import { Header } from './components/Header';
import { FleetOverview } from './components/FleetOverview';
import { EngineDetail } from './components/EngineDetail';
import { PriorityTable } from './components/PriorityTable';
import { StreamSimulator } from './components/StreamSimulator';
import { DataQualityModal } from './components/DataQualityModal';
import { MaintenanceCopilot } from './components/MaintenanceCopilot';
import { KnowledgeAndNLPExplorer } from './components/KnowledgeAndNLPExplorer';
import { MultiAgentWorkflowPanel } from './components/MultiAgentWorkflowPanel';
import { AdvancedAnalyticsPanel } from './components/AdvancedAnalyticsPanel';
import { LiveStreamingAndAlertsPanel } from './components/LiveStreamingAndAlertsPanel';
import { SecurityAndVectorPanel } from './components/SecurityAndVectorPanel';

export const App: React.FC = () => {
  const [fleetSummary, setFleetSummary] = useState<FleetSummary | null>(null);
  const [engines, setEngines] = useState<EngineItem[]>([]);
  const [selectedRiskFilter, setSelectedRiskFilter] = useState<string | null>(null);
  const [selectedEngineId, setSelectedEngineId] = useState<number>(1);
  const [telemetry, setTelemetry] = useState<TelemetryPoint[]>([]);
  const [prediction, setPrediction] = useState<PredictionData | null>(null);
  const [priorities, setPriorities] = useState<PriorityItem[]>([]);
  const [qualityReport, setQualityReport] = useState<DataQualityReport | null>(null);

  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [isLoadingPrediction, setIsLoadingPrediction] = useState<boolean>(false);
  const [statusNotification, setStatusNotification] = useState<string | null>(null);
  const [currentUser, setCurrentUser] = useState<{ username: string; full_name: string; role: string } | null>(
    getStoredUser()
  );

  // Initial load
  useEffect(() => {
    refreshAllData();
  }, []);

  // When selected engine changes, load its telemetry and run prediction
  useEffect(() => {
    if (selectedEngineId) {
      loadEngineData(selectedEngineId);
    }
  }, [selectedEngineId]);

  const showNotification = (msg: string) => {
    setStatusNotification(msg);
    setTimeout(() => setStatusNotification(null), 5000);
  };

  const refreshAllData = async () => {
    setIsLoading(true);
    try {
      const [summaryData, enginesData, priorityData] = await Promise.all([
        api.getFleetSummary(),
        api.listEngines(selectedRiskFilter || undefined),
        api.getMaintenancePriorities(),
      ]);
      setFleetSummary(summaryData);
      setEngines(enginesData);
      setPriorities(priorityData);
      if (enginesData.length > 0 && !selectedEngineId) {
        setSelectedEngineId(enginesData[0].engine_id);
      }
    } catch (err: any) {
      console.error(err);
      showNotification(`Failed to load fleet data: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const loadEngineData = async (eid: number) => {
    try {
      const telem = await api.getEngineTelemetry(eid);
      setTelemetry(telem);
      // Auto run prediction
      handleRunPrediction(eid);
    } catch (err: any) {
      console.error(err);
    }
  };

  const handleRunPrediction = async (eid: number) => {
    setIsLoadingPrediction(true);
    try {
      const pred = await api.predictRUL(eid);
      setPrediction(pred);
    } catch (err: any) {
      showNotification(`Prediction error: ${err.message}`);
    } finally {
      setIsLoadingPrediction(false);
    }
  };

  const handleValidateDataset = async () => {
    setIsLoading(true);
    try {
      const rep = await api.loadAndValidateDataset();
      setQualityReport(rep);
      showNotification('C-MAPSS Data validation complete. Ready for ML.');
      refreshAllData();
    } catch (err: any) {
      showNotification(`Validation error: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleTrainModel = async (algorithm: string) => {
    setIsLoading(true);
    try {
      const res = await api.trainModel(algorithm);
      showNotification(
        `Trained ${res.name}: Validation RMSE=${res.rmse}, MAE=${res.mae}, NASA Score=${res.nasa_score}`
      );
      refreshAllData();
      if (selectedEngineId) {
        handleRunPrediction(selectedEngineId);
      }
    } catch (err: any) {
      showNotification(`Training failed: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0b1120] text-slate-100 flex flex-col font-sans">
      {/* Top Navigation */}
      <Header
        onRefresh={refreshAllData}
        onValidateData={handleValidateDataset}
        onTrainModel={handleTrainModel}
        isLoading={isLoading}
        currentUser={currentUser}
      />

      {/* Main Dashboard Layout */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-6 space-y-6">
        {/* Status Notification Toast */}
        {statusNotification && (
          <div className="bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 px-4 py-2.5 rounded-lg text-xs flex items-center justify-between font-mono animate-fadeIn">
            <span>{statusNotification}</span>
            <button
              onClick={() => setStatusNotification(null)}
              className="text-slate-400 hover:text-white ml-4"
            >
              ✕
            </button>
          </div>
        )}

        {/* 1. Fleet Overview KPI Row */}
        <FleetOverview
          summary={fleetSummary}
          selectedRisk={selectedRiskFilter}
          onSelectRisk={(r) => {
            setSelectedRiskFilter(r);
            api.listEngines(r || undefined).then(setEngines);
          }}
        />

        {/* 2. Middle Row: Interactive Engine Detail & Sensor Trends */}
        <EngineDetail
          engineId={selectedEngineId}
          telemetry={telemetry}
          prediction={prediction}
          onRunPrediction={handleRunPrediction}
          isLoadingPrediction={isLoadingPrediction}
        />

        {/* Phase 7: Enterprise Security, RBAC & pgvector Store */}
        <SecurityAndVectorPanel onAuthChanged={setCurrentUser} />

        {/* Phase 6: Live Telemetry Streaming, Alerting & Drift Auto-Retraining */}
        <LiveStreamingAndAlertsPanel
          selectedEngineId={selectedEngineId}
          onRefreshFleet={refreshAllData}
        />

        {/* Phase 4: Deep Learning, Autoencoder, XAI & Drift Studio */}
        <AdvancedAnalyticsPanel />

        {/* Phase 3: LangGraph Multi-Agent Orchestrator */}
        <MultiAgentWorkflowPanel
          selectedEngineId={selectedEngineId}
          onRefreshFleet={refreshAllData}
        />

        {/* Phase 2: Industrial Maintenance Copilot & Knowledge Intelligence */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <MaintenanceCopilot
            selectedEngineId={selectedEngineId}
            currentPredictionRul={prediction?.predicted_rul}
            currentRiskLevel={prediction?.risk_level}
            contributingSensors={prediction?.contributing_anomaly_sensors}
          />
          <KnowledgeAndNLPExplorer />
        </div>

        {/* 3. Bottom Row: Simulator & Prioritized Maintenance Queue */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1">
            <StreamSimulator
              engineId={selectedEngineId}
              onStep={api.stepSimulator}
              onReset={api.resetSimulator}
              onRefreshData={() => {
                loadEngineData(selectedEngineId);
                api.getMaintenancePriorities().then(setPriorities);
              }}
            />
          </div>

          <div className="lg:col-span-2">
            <PriorityTable
              priorities={priorities}
              selectedEngineId={selectedEngineId}
              onSelectEngine={(eid) => setSelectedEngineId(eid)}
            />
          </div>
        </div>
      </main>

      {/* Data Quality Report Modal */}
      <DataQualityModal
        report={qualityReport}
        onClose={() => setQualityReport(null)}
      />

      {/* Footer */}
      <footer className="border-t border-slate-800/80 py-4 px-6 text-center text-xs text-slate-400">
        <p>
          PredictMaint Industrial Asset Intelligence Platform · NASA C-MAPSS Benchmark Dataset
        </p>
      </footer>
    </div>
  );
};

export default App;

