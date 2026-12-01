import React, { useState } from 'react';
import { Bot, Send, BookOpen, AlertTriangle, CheckCircle, FileText } from 'lucide-react';
import { api } from '../api/client';

interface Citation {
  doc_id: string;
  title: string;
  section: string;
  file_path: string;
  relevance_score: number;
}

interface Message {
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  grounded?: boolean;
}

interface MaintenanceCopilotProps {
  selectedEngineId: number;
  currentPredictionRul?: number;
  currentRiskLevel?: string;
  contributingSensors?: string[];
}

export const MaintenanceCopilot: React.FC<MaintenanceCopilotProps> = ({
  selectedEngineId,
  currentPredictionRul,
  currentRiskLevel,
  contributingSensors = [],
}) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content:
        `Hello Chief Engineer. I am your Industrial Maintenance Copilot. I can explain engine health diagnostics, cite OEM overhaul manuals (HPC-402), look up SOP grounding protocols (SOP-109), and interpret fault codes for Engine #${selectedEngineId}.`,
      grounded: true,
    },
  ]);
  const [inputQuery, setInputQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleSend = async (queryText?: string) => {
    const textToSend = queryText || inputQuery;
    if (!textToSend.trim() || isLoading) return;

    const userMsg: Message = { role: 'user', content: textToSend };
    setMessages((prev) => [...prev, userMsg]);
    setInputQuery('');
    setIsLoading(true);

    try {
      const res = await api.queryCopilot({
        query: textToSend,
        engine_id: selectedEngineId,
        predicted_rul: currentPredictionRul,
        risk_level: currentRiskLevel,
        contributing_sensors: contributingSensors,
      });

      const assistantMsg: Message = {
        role: 'assistant',
        content: res.answer,
        citations: res.citations,
        grounded: res.grounded_in_docs,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (e: any) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Copilot service error: ${e.message}. Preserving all existing platform functionality.`,
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const samplePrompts = [
    'Explain cause of abnormal sensor drift on this engine',
    'What is the grounding protocol if RUL is under 25 cycles?',
    'What are the maximum blade tip clearance limits in the HPC manual?',
  ];

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 flex flex-col h-[520px]">
      {/* Header */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-800 shrink-0">
        <div className="flex items-center space-x-2">
          <div className="p-1.5 rounded-lg bg-cyan-500/20 text-cyan-400">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-white font-mono uppercase tracking-wider">
              Industrial Maintenance Copilot (RAG)
            </h2>
            <p className="text-[11px] text-slate-400">
              Grounded in OEM Overhaul Manuals, Borescope SOPs, and Fault Code Guides
            </p>
          </div>
        </div>
        <span className="text-[11px] font-mono text-cyan-400 bg-cyan-500/10 px-2 py-0.5 rounded border border-cyan-500/20">
          Context: Engine #{selectedEngineId}
        </span>
      </div>

      {/* Quick Prompts */}
      <div className="flex gap-2 py-2 overflow-x-auto shrink-0 text-[11px]">
        {samplePrompts.map((p, idx) => (
          <button
            key={idx}
            onClick={() => handleSend(p)}
            className="whitespace-nowrap bg-slate-800/70 hover:bg-slate-800 border border-slate-700/60 text-slate-300 px-2.5 py-1 rounded-md transition-colors"
          >
            {p}
          </button>
        ))}
      </div>

      {/* Messages Scroll Area */}
      <div className="flex-1 overflow-y-auto space-y-3.5 pr-2 py-2">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex flex-col ${
              m.role === 'user' ? 'items-end' : 'items-start'
            }`}
          >
            <div
              className={`max-w-[88%] rounded-xl p-3 text-xs leading-relaxed ${
                m.role === 'user'
                  ? 'bg-cyan-600 text-white rounded-br-none'
                  : 'bg-slate-950/80 border border-slate-800/90 text-slate-200 rounded-bl-none'
              }`}
            >
              <div className="whitespace-pre-wrap">{m.content}</div>

              {/* Citations Box */}
              {m.citations && m.citations.length > 0 && (
                <div className="mt-3 pt-2.5 border-t border-slate-800/80 space-y-1.5">
                  <div className="flex items-center space-x-1 text-[10px] font-mono text-cyan-400 font-semibold uppercase">
                    <BookOpen className="w-3 h-3" />
                    <span>Verified Knowledge Base Citations:</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {m.citations.map((c, cIdx) => (
                      <div
                        key={cIdx}
                        className="p-1.5 rounded bg-slate-900 border border-slate-800 text-[10px] text-slate-300 font-mono"
                        title={c.file_path}
                      >
                        <span className="font-bold text-cyan-300">[{c.doc_id}]</span> {c.section} (Sim: {(c.relevance_score * 100).toFixed(0)}%)
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
        {isLoading && (
          <div className="flex items-center space-x-2 text-xs text-slate-400">
            <Bot className="w-4 h-4 animate-spin text-cyan-400" />
            <span>Retrieving technical manuals & synthesizing grounded response...</span>
          </div>
        )}
      </div>

      {/* Input Bar */}
      <div className="pt-2 border-t border-slate-800 shrink-0">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="flex items-center space-x-2"
        >
          <input
            type="text"
            value={inputQuery}
            onChange={(e) => setInputQuery(e.target.value)}
            placeholder="Ask Copilot regarding engine degradation, SOP protocol, or repair manuals..."
            className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-500"
          />
          <button
            type="submit"
            disabled={isLoading || !inputQuery.trim()}
            className="p-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white disabled:opacity-50 transition-colors shadow-md shadow-cyan-600/20"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
};

