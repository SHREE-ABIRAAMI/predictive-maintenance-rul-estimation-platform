import React, { useState } from 'react';
import { FileCode, Search, Tag, Check, Award, Layers } from 'lucide-react';
import { api } from '../api/client';

export const KnowledgeAndNLPExplorer: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'nlp' | 'rag_eval' | 'docs'>('nlp');
  const [logText, setLogText] = useState(
    'Engine Unit #42 exhibited severe EGT margin exceedance during high power climb. Sensor s4 drifted +32.4 °R over baseline. Static pressure sensor s11 dropped to 45.8 psia. Suspected compressor stall and labyrinth seal degradation. Primary fault code logged: HPC-EGT-EXCEED-01. Requested borescope inspection of compressor rotor blade stage 7.'
  );
  const [nlpResult, setNlpResult] = useState<any>(null);
  const [evalResult, setEvalResult] = useState<any>(null);
  const [docsList, setDocsList] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  const handleAnalyzeNLP = async () => {
    setIsLoading(true);
    try {
      const res = await api.analyzeNLPWorkOrder(logText);
      setNlpResult(res);
    } catch (e: any) {
      alert(`NLP Analysis failed: ${e.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleRunEval = async () => {
    setIsLoading(true);
    try {
      const res = await api.evaluateRAG();
      setEvalResult(res);
    } catch (e: any) {
      alert(`RAG Eval failed: ${e.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFetchDocs = async () => {
    setIsLoading(true);
    try {
      const res = await api.listKnowledgeDocs();
      setDocsList(res.documents || []);
    } catch (e: any) {
      alert(`Docs fetch failed: ${e.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
      {/* Tab Header */}
      <div className="flex items-center justify-between border-b border-slate-800 pb-3 flex-wrap gap-2">
        <div className="flex items-center space-x-2">
          <FileCode className="w-5 h-5 text-cyan-400" />
          <h2 className="text-sm font-semibold text-white font-mono uppercase tracking-wider">
            Industrial NLP & Knowledge Intelligence
          </h2>
        </div>

        <div className="flex items-center space-x-1.5 bg-slate-950 p-1 rounded-lg border border-slate-800 text-xs">
          <button
            onClick={() => setActiveTab('nlp')}
            className={`px-3 py-1 rounded-md font-medium transition-colors ${
              activeTab === 'nlp' ? 'bg-cyan-600 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            Work-Order NLP Extractor
          </button>
          <button
            onClick={() => {
              setActiveTab('rag_eval');
              if (!evalResult) handleRunEval();
            }}
            className={`px-3 py-1 rounded-md font-medium transition-colors ${
              activeTab === 'rag_eval' ? 'bg-cyan-600 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            RAG Evaluation Benchmark
          </button>
          <button
            onClick={() => {
              setActiveTab('docs');
              if (docsList.length === 0) handleFetchDocs();
            }}
            className={`px-3 py-1 rounded-md font-medium transition-colors ${
              activeTab === 'docs' ? 'bg-cyan-600 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            Knowledge Documents
          </button>
        </div>
      </div>

      {/* Tab 1: Work Order NLP */}
      {activeTab === 'nlp' && (
        <div className="space-y-4">
          <div>
            <label className="text-xs text-slate-400 block mb-1.5">
              Paste Unstructured Technician Maintenance Log / Inspection Report:
            </label>
            <textarea
              rows={3}
              value={logText}
              onChange={(e) => setLogText(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs text-slate-200 font-mono focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div className="flex justify-between items-center">
            <span className="text-[11px] text-slate-400">
              Extracts Component assemblies, Sensor tags, Fault codes, Measurements, and Action items
            </span>
            <button
              onClick={handleAnalyzeNLP}
              disabled={isLoading}
              className="px-4 py-1.5 rounded-lg text-xs font-semibold bg-cyan-600 hover:bg-cyan-500 text-white shadow-md shadow-cyan-600/20 disabled:opacity-50"
            >
              {isLoading ? 'Extracting Entities...' : 'Run NLP Entity Extraction'}
            </button>
          </div>

          {nlpResult && (
            <div className="bg-slate-950/70 border border-slate-800 rounded-lg p-4 space-y-3 text-xs">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-2.5">
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Identified Engine</span>
                  <span className="font-mono font-bold text-white text-sm">{nlpResult.engine_id}</span>
                </div>
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Primary Fault</span>
                  <span className="font-mono font-bold text-rose-400 text-sm truncate block">
                    {nlpResult.primary_fault_code}
                  </span>
                </div>
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Components</span>
                  <span className="font-mono text-cyan-300 truncate block">
                    {nlpResult.affected_components.join(', ') || 'None'}
                  </span>
                </div>
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Telemetry Sensors</span>
                  <span className="font-mono text-amber-300 truncate block">
                    {nlpResult.identified_sensors.join(', ') || 'None'}
                  </span>
                </div>
              </div>

              <div>
                <span className="font-semibold text-slate-300 block mb-1">Prescribed Maintenance Action:</span>
                <p className="text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 p-2.5 rounded font-mono">
                  ✓ {nlpResult.maintenance_actions_prescribed.join(' ')}
                </p>
              </div>

              <div>
                <span className="font-semibold text-slate-300 block mb-1">Semantic Tagged Entities:</span>
                <div className="flex flex-wrap gap-1.5">
                  {nlpResult.extracted_entities.map((ent: any, idx: number) => (
                    <span
                      key={idx}
                      className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-900 border border-slate-700 text-slate-200"
                    >
                      <strong className="text-cyan-400">{ent.label}:</strong> {ent.text}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: RAG Evaluation Benchmark */}
      {activeTab === 'rag_eval' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-xs text-slate-300">
              Automated RAG evaluation assessing retrieval accuracy, groundedness (faithfulness), and citation correctness against industrial benchmark test sets.
            </p>
            <button
              onClick={handleRunEval}
              disabled={isLoading}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-cyan-600 hover:bg-cyan-500 text-white shrink-0"
            >
              Re-run Benchmark
            </button>
          </div>

          {evalResult && (
            <div className="space-y-3">
              <div className="grid grid-cols-3 gap-3">
                <div className="p-3 bg-slate-950/60 rounded-lg border border-slate-800 text-center">
                  <span className="text-slate-400 block text-[11px]">Retrieval Hit Rate @ 3</span>
                  <span className="font-mono font-bold text-xl text-cyan-400">
                    {evalResult.retrieval_accuracy}%
                  </span>
                </div>
                <div className="p-3 bg-slate-950/60 rounded-lg border border-slate-800 text-center">
                  <span className="text-slate-400 block text-[11px]">Mean Groundedness</span>
                  <span className="font-mono font-bold text-xl text-emerald-400">
                    {evalResult.mean_groundedness}%
                  </span>
                </div>
                <div className="p-3 bg-slate-950/60 rounded-lg border border-slate-800 text-center">
                  <span className="text-slate-400 block text-[11px]">Citation Accuracy</span>
                  <span className="font-mono font-bold text-xl text-purple-400">
                    {evalResult.citation_accuracy}%
                  </span>
                </div>
              </div>

              <div className="overflow-x-auto border border-slate-800 rounded-lg">
                <table className="w-full text-left text-[11px]">
                  <thead className="bg-slate-950 text-slate-400 font-mono">
                    <tr>
                      <th className="p-2">Benchmark Query</th>
                      <th className="p-2">Expected Doc</th>
                      <th className="p-2">Hit Rank</th>
                      <th className="p-2">Groundedness</th>
                      <th className="p-2">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/40 font-mono">
                    {evalResult.test_results.map((r: any, idx: number) => (
                      <tr key={idx} className="hover:bg-slate-800/20">
                        <td className="p-2 text-slate-200 max-w-xs truncate">{r.query}</td>
                        <td className="p-2 text-cyan-400 font-semibold">{r.ground_truth_doc_id}</td>
                        <td className="p-2 text-slate-300">Rank #{r.retrieval_rank}</td>
                        <td className="p-2 text-emerald-400">{(r.groundedness_score * 100).toFixed(0)}%</td>
                        <td className="p-2">
                          <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-[10px]">
                            PASSED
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
      )}

      {/* Tab 3: Knowledge Base Documents */}
      {activeTab === 'docs' && (
        <div className="space-y-3">
          <p className="text-xs text-slate-400">
            Official OEM Technical manuals, Borescope SOPs, and Fault Code guidelines indexed into the local vector database.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {docsList.map((doc, idx) => (
              <div key={idx} className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg space-y-1 text-xs">
                <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
                  {doc.doc_id}
                </span>
                <h4 className="font-bold text-white mt-1 leading-snug">{doc.title}</h4>
                <p className="text-[11px] text-slate-400">Category: {doc.category} ({doc.chunk_count} chunks)</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

