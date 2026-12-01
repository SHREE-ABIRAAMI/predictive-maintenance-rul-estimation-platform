import React, { useEffect, useState } from 'react';
import { Database, KeyRound, LogOut, RefreshCw, Search, ShieldCheck } from 'lucide-react';
import { api, getStoredUser } from '../api/client';

interface SecurityAndVectorPanelProps {
  onAuthChanged: (user: { username: string; full_name: string; role: string } | null) => void;
}

const ROLE_PRESETS = [
  { label: 'Chief Engineer', username: 'chief_engineer', password: 'PredictMaint!Chief2026', role: 'CHIEF_ENGINEER' },
  { label: 'Reliability Eng', username: 'reliability_eng', password: 'PredictMaint!Eng2026', role: 'RELIABILITY_ENGINEER' },
  { label: 'Operator', username: 'operator', password: 'PredictMaint!Ops2026', role: 'OPERATOR' },
];

export const SecurityAndVectorPanel: React.FC<SecurityAndVectorPanelProps> = ({
  onAuthChanged,
}) => {
  const [user, setUser] = useState(getStoredUser());
  const [username, setUsername] = useState('chief_engineer');
  const [password, setPassword] = useState('PredictMaint!Chief2026');
  const [authError, setAuthError] = useState<string | null>(null);
  const [authLoading, setAuthLoading] = useState(false);

  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [vectorStatus, setVectorStatus] = useState<any>(null);
  const [vectorQuery, setVectorQuery] = useState('HPC blade erosion grounding threshold');
  const [vectorResults, setVectorResults] = useState<any[]>([]);
  const [reindexing, setReindexing] = useState(false);

  const refreshSecurityState = async () => {
    try {
      const vecStat = await api.getVectorStatus();
      setVectorStatus(vecStat);
    } catch (e) {
      console.error(e);
    }
    try {
      const logsRes = await api.getAuditLogs(15);
      setAuditLogs(logsRes.audit_logs || []);
    } catch {
      setAuditLogs([]);
    }
  };

  useEffect(() => {
    refreshSecurityState();
  }, [user]);

  const handleLogin = async (u: string = username, p: string = password) => {
    setAuthLoading(true);
    setAuthError(null);
    try {
      const data = await api.login(u, p);
      setUser(data.user);
      onAuthChanged(data.user);
      await refreshSecurityState();
    } catch (err: any) {
      setAuthError(err.message || 'Sign-in failed');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    api.logout();
    setUser(null);
    onAuthChanged(null);
  };

  const handleReindex = async () => {
    setReindexing(true);
    try {
      const res = await api.reindexVectors();
      setVectorStatus(res);
      await refreshSecurityState();
    } catch (err: any) {
      setAuthError(err.message);
    } finally {
      setReindexing(false);
    }
  };

  const handleVectorSearch = async () => {
    if (!vectorQuery.trim()) return;
    try {
      const res = await api.vectorSearch(vectorQuery, 3);
      setVectorResults(res.results || []);
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-slate-100 shadow-xl space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-emerald-400" />
            <h2 className="text-xl font-bold tracking-tight text-white">
              Phase 7: Enterprise RBAC Security, Audit Trail & pgvector RAG Store
            </h2>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            HS256 JWT authentication, role-gated HITL grounding & retraining controls, compliance audit log, and persistent vector embeddings.
          </p>
        </div>

        {user ? (
          <div className="flex items-center gap-3 bg-emerald-950/40 border border-emerald-800/60 px-3 py-2 rounded-lg">
            <div className="text-xs">
              <div className="font-semibold text-white">{user.full_name}</div>
              <div className="font-mono text-emerald-300">{user.username} · {user.role}</div>
            </div>
            <button
              onClick={handleLogout}
              className="flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs text-slate-200"
            >
              <LogOut className="w-3.5 h-3.5" />
              Sign Out
            </button>
          </div>
        ) : (
          <span className="text-xs font-mono px-2.5 py-1 rounded bg-slate-800 text-slate-300 border border-slate-700">
            Unauthenticated Dev Context
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: JWT Sign-In & Role Switcher */}
        <div className="bg-slate-800/50 border border-slate-800 rounded-xl p-4 space-y-4">
          <div className="flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-cyan-400" />
            <h3 className="text-sm font-semibold text-white">JWT Authentication & RBAC Role Switcher</h3>
          </div>

          <div className="flex flex-wrap gap-2">
            {ROLE_PRESETS.map((preset) => (
              <button
                key={preset.username}
                onClick={() => {
                  setUsername(preset.username);
                  setPassword(preset.password);
                  handleLogin(preset.username, preset.password);
                }}
                className={`px-2.5 py-1 rounded text-xs font-mono border transition ${
                  user?.username === preset.username
                    ? 'bg-emerald-600/30 border-emerald-500 text-emerald-200'
                    : 'bg-slate-900 border-slate-700 text-slate-300 hover:bg-slate-800'
                }`}
              >
                {preset.label} ({preset.role})
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Username"
              className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white"
            />
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
              className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white"
            />
            <button
              onClick={() => handleLogin()}
              disabled={authLoading}
              className="bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg px-3 py-1.5 text-xs font-semibold disabled:opacity-50"
            >
              {authLoading ? 'Signing in...' : 'Sign In (JWT)'}
            </button>
          </div>

          {authError && (
            <div className="text-xs text-rose-300 bg-rose-950/50 border border-rose-800 rounded px-3 py-2">
              {authError}
            </div>
          )}

          {/* Recent Audit Logs */}
          <div className="pt-2">
            <div className="flex items-center justify-between mb-2">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Security Audit Trail
              </h4>
              <button
                onClick={refreshSecurityState}
                className="text-[11px] text-cyan-400 hover:underline"
              >
                Refresh
              </button>
            </div>
            <div className="max-h-44 overflow-y-auto border border-slate-800 rounded-lg">
              {auditLogs.length === 0 ? (
                <div className="text-xs text-slate-500 p-4 text-center">
                  Sign in as Reliability or Chief Engineer to view audit logs.
                </div>
              ) : (
                <table className="w-full text-left text-[11px] text-slate-300">
                  <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="py-1.5 px-2">Actor</th>
                      <th className="py-1.5 px-2">Action</th>
                      <th className="py-1.5 px-2">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {auditLogs.map((log) => (
                      <tr key={log.id}>
                        <td className="py-1.5 px-2 font-mono">{log.actor_username} ({log.actor_role})</td>
                        <td className="py-1.5 px-2 font-mono text-cyan-300">{log.action}</td>
                        <td className="py-1.5 px-2">
                          <span
                            className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                              log.status === 'SUCCESS'
                                ? 'bg-emerald-950 text-emerald-300'
                                : 'bg-rose-950 text-rose-300'
                            }`}
                          >
                            {log.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        </div>

        {/* Right: pgvector / Persistent Vector Store */}
        <div className="bg-slate-800/50 border border-slate-800 rounded-xl p-4 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Database className="w-4 h-4 text-indigo-400" />
              <h3 className="text-sm font-semibold text-white">Persistent RAG Vector Store</h3>
            </div>
            <button
              onClick={handleReindex}
              disabled={reindexing}
              className="flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${reindexing ? 'animate-spin' : ''}`} />
              Reindex Vectors
            </button>
          </div>

          {vectorStatus && (
            <div className="grid grid-cols-3 gap-3">
              <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-3">
                <div className="text-[10px] uppercase text-slate-400">Backend</div>
                <div className="text-xs font-mono font-bold text-indigo-300 mt-1">
                  {vectorStatus.backend}
                </div>
              </div>
              <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-3">
                <div className="text-[10px] uppercase text-slate-400">Indexed Chunks</div>
                <div className="text-sm font-mono font-bold text-white mt-1">
                  {vectorStatus.indexed_chunks}
                </div>
              </div>
              <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-3">
                <div className="text-[10px] uppercase text-slate-400">Dimensions</div>
                <div className="text-sm font-mono font-bold text-emerald-400 mt-1">
                  {vectorStatus.embedding_dim}-d
                </div>
              </div>
            </div>
          )}

          <div className="flex gap-2">
            <input
              value={vectorQuery}
              onChange={(e) => setVectorQuery(e.target.value)}
              placeholder="Semantic vector search query..."
              className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white"
            />
            <button
              onClick={handleVectorSearch}
              className="flex items-center gap-1 bg-slate-700 hover:bg-slate-600 text-white px-3 py-1.5 rounded-lg text-xs font-semibold"
            >
              <Search className="w-3.5 h-3.5" />
              Search
            </button>
          </div>

          {vectorResults.length > 0 && (
            <div className="space-y-2 max-h-44 overflow-y-auto">
              {vectorResults.map((res: any, idx: number) => (
                <div key={idx} className="bg-slate-900/70 border border-slate-800 rounded-lg p-2.5 text-xs">
                  <div className="flex justify-between font-mono text-[11px] text-indigo-300 mb-1">
                    <span>{res.chunk?.title} · {res.chunk?.section}</span>
                    <span>score: {res.similarity_score}</span>
                  </div>
                  <p className="text-slate-400 line-clamp-2">{res.chunk?.content}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

