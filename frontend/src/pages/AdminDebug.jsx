import React, { useState, useEffect } from 'react';
import PageContainer from '../components/layout/PageContainer';
import api from '../api/client';
import { 
  Terminal, 
  Search, 
  Database, 
  Activity, 
  Zap, 
  Clock,
  Layers,
  FileText
} from 'lucide-react';

export default function AdminDebug() {
  const [status, setStatus] = useState(null);
  const [testQuery, setTestQuery] = useState('React FastAPI experience projects');
  const [retrievalResults, setRetrievalResults] = useState(null);
  const [testing, setTesting] = useState(false);

  const loadStatus = async () => {
    try {
      const res = await api.get('/admin/status');
      setStatus(res.data);
    } catch (err) {
      console.error("Error loading system status:", err);
    }
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const handleRetrievalTest = async (e) => {
    e?.preventDefault();
    if (!testQuery.trim()) return;

    setTesting(true);
    try {
      const res = await api.post('/admin/retrieval-test', {
        query: testQuery,
        top_k: 5
      });
      setRetrievalResults(res.data);
    } catch (err) {
      console.error("Error testing retrieval:", err);
    } finally {
      setTesting(false);
    }
  };

  return (
    <PageContainer
      title="Admin & Developer Debugger Console"
      subtitle="Inspect live vector database chunks, retrieval similarity scores, RAG latency, and document processing health."
    >
      <div className="space-y-6">
        {/* RAG Pipeline Metrics Row */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-1">
            <div className="flex items-center justify-between text-xs text-gray-400 font-semibold">
              <span>Backend Status</span>
              <Activity className="h-4 w-4 text-emerald-500" />
            </div>
            <p className="text-xl font-bold text-emerald-600 dark:text-emerald-400 capitalize">
              {status?.backend_status || 'Healthy'}
            </p>
          </div>

          <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-1">
            <div className="flex items-center justify-between text-xs text-gray-400 font-semibold">
              <span>Total Indexed Chunks</span>
              <Layers className="h-4 w-4 text-indigo-500" />
            </div>
            <p className="text-xl font-bold text-gray-900 dark:text-white font-mono">
              {status?.total_chunks ?? 0}
            </p>
          </div>

          <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-1">
            <div className="flex items-center justify-between text-xs text-gray-400 font-semibold">
              <span>Vector Database</span>
              <Database className="h-4 w-4 text-purple-500" />
            </div>
            <p className="text-sm font-bold text-gray-900 dark:text-white truncate mt-1">
              {status?.vector_store || 'Qdrant (In-Memory)'}
            </p>
          </div>

          <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-1">
            <div className="flex items-center justify-between text-xs text-gray-400 font-semibold">
              <span>LLM Engine</span>
              <Zap className="h-4 w-4 text-amber-500" />
            </div>
            <p className="text-sm font-bold text-gray-900 dark:text-white truncate mt-1">
              {status?.llm_model || 'gemini-2.5-flash'}
            </p>
          </div>
        </div>

        {/* Retrieval Playground Form */}
        <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
          <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
            <Terminal className="h-5 w-5 text-indigo-500" />
            <span>Vector Retrieval Playground</span>
          </h3>

          <form onSubmit={handleRetrievalTest} className="flex gap-3">
            <input
              type="text"
              value={testQuery}
              onChange={(e) => setTestQuery(e.target.value)}
              placeholder="Enter test search query..."
              className="flex-1 px-4 py-2.5 rounded-xl bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 text-sm text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <button
              type="submit"
              disabled={testing}
              className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm flex items-center space-x-2 shadow-md shadow-indigo-500/20 transition-all disabled:opacity-50"
            >
              <Search className="h-4 w-4" />
              <span>{testing ? 'Testing...' : 'Execute Retrieval'}</span>
            </button>
          </form>

          {/* Results Output */}
          {retrievalResults && (
            <div className="space-y-4 pt-4 border-t border-gray-200 dark:border-gray-800">
              <div className="flex items-center justify-between text-xs font-semibold text-gray-400">
                <span>Chunks Found: {retrievalResults.chunks_found}</span>
                <span className="flex items-center space-x-1 text-emerald-500">
                  <Clock className="h-3.5 w-3.5" />
                  <span>Latency: {retrievalResults.latency_ms} ms</span>
                </span>
              </div>

              <div className="space-y-3">
                {retrievalResults.results.map((r, idx) => (
                  <div
                    key={idx}
                    className="p-4 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60 space-y-2"
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-bold text-indigo-600 dark:text-indigo-400 flex items-center space-x-1">
                        <FileText className="h-3.5 w-3.5" />
                        <span>{r.filename} {r.page_number ? `(Page ${r.page_number})` : ''}</span>
                      </span>
                      <span className="px-2 py-0.5 rounded font-mono font-bold bg-indigo-500/10 text-indigo-600">
                        Similarity: {(r.score * 100).toFixed(1)}%
                      </span>
                    </div>
                    <p className="text-xs text-gray-700 dark:text-gray-300 font-mono bg-white dark:bg-gray-900 p-3 rounded-lg border border-gray-200 dark:border-gray-800">
                      {r.snippet}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </PageContainer>
  );
}
