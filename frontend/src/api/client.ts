import {
  FleetSummary,
  EngineItem,
  TelemetryPoint,
  PredictionData,
  PriorityItem,
  DataQualityReport,
  MLModelInfo
} from '../types';

const API_BASE = '/api/v1';
const TOKEN_KEY = 'predictmaint_token';
const USER_KEY = 'predictmaint_user';

export function getStoredToken(): string | null {
  return typeof window !== 'undefined' ? localStorage.getItem(TOKEN_KEY) : null;
}

export function getStoredUser(): { username: string; full_name: string; role: string } | null {
  if (typeof window === 'undefined') return null;
  const raw = localStorage.getItem(USER_KEY);
  try {
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function clearStoredAuth(): void {
  if (typeof window !== 'undefined') {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }
}

async function apiFetch(url: string, options: RequestInit = {}): Promise<Response> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  return fetch(url, { ...options, headers });
}

export const api = {
  async getFleetSummary(): Promise<FleetSummary> {
    const res = await apiFetch(`${API_BASE}/fleet/summary`);
    if (!res.ok) throw new Error('Failed to fetch fleet summary');
    return res.json();
  },

  async listEngines(riskLevel?: string): Promise<EngineItem[]> {
    const url = riskLevel ? `${API_BASE}/fleet/engines?risk_level=${riskLevel}` : `${API_BASE}/fleet/engines`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to fetch engines list');
    return res.json();
  },

  async getEngineDetail(engineId: number): Promise<EngineItem> {
    const res = await fetch(`${API_BASE}/engines/${engineId}`);
    if (!res.ok) throw new Error(`Failed to fetch engine ${engineId}`);
    return res.json();
  },

  async getEngineTelemetry(engineId: number): Promise<TelemetryPoint[]> {
    const res = await fetch(`${API_BASE}/engines/${engineId}/telemetry`);
    if (!res.ok) throw new Error(`Failed to fetch telemetry for engine ${engineId}`);
    return res.json();
  },

  async predictRUL(engineId: number, modelName: string = 'RandomForest'): Promise<PredictionData> {
    const res = await fetch(`${API_BASE}/predictions/rul`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ engine_id: engineId, model_name: modelName }),
    });
    if (!res.ok) throw new Error(`Prediction failed for engine ${engineId}`);
    return res.json();
  },

  async trainModel(algorithm: string): Promise<any> {
    const res = await fetch(`${API_BASE}/models/train`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ algorithm }),
    });
    if (!res.ok) throw new Error(`Model training failed for ${algorithm}`);
    return res.json();
  },

  async listModels(): Promise<MLModelInfo[]> {
    const res = await fetch(`${API_BASE}/models`);
    if (!res.ok) throw new Error('Failed to fetch models');
    return res.json();
  },

  async getMaintenancePriorities(): Promise<PriorityItem[]> {
    const res = await fetch(`${API_BASE}/maintenance/priorities`);
    if (!res.ok) throw new Error('Failed to fetch maintenance priorities');
    return res.json();
  },

  async loadAndValidateDataset(): Promise<DataQualityReport> {
    const res = await fetch(`${API_BASE}/data/load-default`, { method: 'POST' });
    if (!res.ok) throw new Error('Failed to load and validate dataset');
    return res.json();
  },

  async stepSimulator(engineId: number, stepSize: number = 2): Promise<any> {
    const res = await fetch(`${API_BASE}/simulator/step`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ engine_id: engineId, step_size: stepSize }),
    });
    if (!res.ok) throw new Error('Simulation step failed');
    return res.json();
  },

  async resetSimulator(engineId: number): Promise<any> {
    const res = await fetch(`${API_BASE}/simulator/reset/${engineId}`, { method: 'POST' });
    if (!res.ok) throw new Error('Simulation reset failed');
    return res.json();
  },

  async queryCopilot(payload: {
    query: string;
    engine_id?: number;
    predicted_rul?: number;
    risk_level?: string;
    contributing_sensors?: string[];
  }): Promise<any> {
    const res = await fetch(`${API_BASE}/copilot/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error('Failed to query Copilot');
    return res.json();
  },

  async analyzeNLPWorkOrder(rawText: string): Promise<any> {
    const res = await fetch(`${API_BASE}/nlp/analyze-work-order`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ raw_text: rawText }),
    });
    if (!res.ok) throw new Error('NLP extraction failed');
    return res.json();
  },

  async evaluateRAG(): Promise<any> {
    const res = await fetch(`${API_BASE}/rag/evaluate`);
    if (!res.ok) throw new Error('RAG Evaluation benchmark failed');
    return res.json();
  },

  async listKnowledgeDocs(): Promise<any> {
    const res = await fetch(`${API_BASE}/knowledge/documents`);
    if (!res.ok) throw new Error('Failed to list knowledge docs');
    return res.json();
  },

  async triggerAgentWorkflow(engineId: number, modelName: string = 'RandomForest'): Promise<any> {
    const res = await fetch(`${API_BASE}/agents/workflow/trigger`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ engine_id: engineId, model_name: modelName }),
    });
    if (!res.ok) throw new Error('Multi-Agent workflow trigger failed');
    return res.json();
  },

  async listAgentWorkflows(): Promise<any> {
    const res = await fetch(`${API_BASE}/agents/workflows`);
    if (!res.ok) throw new Error('Failed to list agent workflows');
    return res.json();
  },

  async approveAction(payload: {
    workflow_id: string;
    approved: boolean;
    approved_by?: string;
    comments?: string;
  }): Promise<any> {
    const res = await apiFetch(`${API_BASE}/agents/workflow/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error('Action approval submission failed (Chief Engineer role required)');
    return res.json();
  },

  async streamTick(engineId: number, stepSize: number = 2): Promise<any> {
    const res = await fetch(`${API_BASE}/stream/tick`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ engine_id: engineId, step_size: stepSize, loop: true }),
    });
    if (!res.ok) throw new Error('Live stream tick failed');
    return res.json();
  },

  async listAlerts(acknowledged?: boolean): Promise<any> {
    const qs = acknowledged === undefined ? '' : `?acknowledged=${acknowledged}`;
    const res = await fetch(`${API_BASE}/alerts${qs}`);
    if (!res.ok) throw new Error('Failed to fetch alerts');
    return res.json();
  },

  async acknowledgeAlert(alertId: number, acknowledgedBy: string = 'Reliability-Engineer'): Promise<any> {
    const res = await fetch(`${API_BASE}/alerts/${alertId}/acknowledge`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ acknowledged_by: acknowledgedBy }),
    });
    if (!res.ok) throw new Error(`Failed to acknowledge alert ${alertId}`);
    return res.json();
  },

  async getAlertRules(): Promise<any> {
    const res = await fetch(`${API_BASE}/alerts/rules`);
    if (!res.ok) throw new Error('Failed to load alert rules');
    return res.json();
  },

  async updateAlertRules(rules: {
    low_rul_critical: number;
    low_rul_warning: number;
    anomaly_score_threshold: number;
    health_index_warning: number;
    drift_min_sensors: number;
  }): Promise<any> {
    const res = await apiFetch(`${API_BASE}/alerts/rules`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(rules),
    });
    if (!res.ok) throw new Error('Failed to update alert rules (check role permissions)');
    return res.json();
  },

  async triggerDriftRetrain(payload: {
    algorithm?: string;
    baseline_split_cycle?: number;
    min_drifted_sensors?: number;
    force?: boolean;
  } = {}): Promise<any> {
    const res = await apiFetch(`${API_BASE}/retrain/check-and-run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error('Drift-triggered retraining failed (check role permissions)');
    return res.json();
  },

  async getRetrainHistory(): Promise<any> {
    const res = await apiFetch(`${API_BASE}/retrain/history`);
    if (!res.ok) throw new Error('Failed to load retraining history');
    return res.json();
  },

  async login(username: string, password: string): Promise<any> {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    if (!res.ok) throw new Error('Invalid credentials');
    const data = await res.json();
    if (typeof window !== 'undefined') {
      localStorage.setItem(TOKEN_KEY, data.access_token);
      localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    }
    return data;
  },

  logout(): void {
    clearStoredAuth();
  },

  async getAuthStatus(): Promise<any> {
    const res = await apiFetch(`${API_BASE}/auth/status`);
    if (!res.ok) throw new Error('Failed to check auth status');
    return res.json();
  },

  async getAuditLogs(limit: number = 25): Promise<any> {
    const res = await apiFetch(`${API_BASE}/auth/audit-logs?limit=${limit}`);
    if (!res.ok) throw new Error('Audit log access requires Reliability or Chief Engineer role');
    return res.json();
  },

  async getVectorStatus(): Promise<any> {
    const res = await apiFetch(`${API_BASE}/knowledge/vector-status`);
    if (!res.ok) throw new Error('Failed to load vector store status');
    return res.json();
  },

  async reindexVectors(): Promise<any> {
    const res = await apiFetch(`${API_BASE}/knowledge/reindex`, { method: 'POST' });
    if (!res.ok) throw new Error('Vector reindex failed (check role permissions)');
    return res.json();
  },

  async vectorSearch(query: string, topK: number = 3): Promise<any> {
    const res = await apiFetch(
      `${API_BASE}/knowledge/vector-search?query=${encodeURIComponent(query)}&top_k=${topK}`
    );
    if (!res.ok) throw new Error('Vector search failed');
    return res.json();
  }
};

