import React, { useState, useEffect } from 'react';
import PageContainer from '../components/layout/PageContainer';
import api from '../api/client';
import { 
  Target, 
  Sparkles, 
  CheckCircle2, 
  AlertTriangle, 
  XCircle, 
  Calendar,
  Loader2
} from 'lucide-react';

export default function SkillGap() {
  const [matrixData, setMatrixData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);

  const loadSkillGap = async () => {
    try {
      const res = await api.post('/skill-gap/analyze', {});
      setMatrixData(res.data);
    } catch (err) {
      console.error("Error loading skill gap analysis:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSkillGap();
  }, []);

  const handleReanalyze = async () => {
    setAnalyzing(true);
    try {
      const res = await api.post('/skill-gap/analyze', {});
      setMatrixData(res.data);
    } catch (err) {
      console.error("Failed to refresh skill gap:", err);
    } finally {
      setAnalyzing(false);
    }
  };

  const renderStatusBadge = (status) => {
    if (status.includes('Strong')) {
      return (
        <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
          <CheckCircle2 className="h-3.5 w-3.5" />
          <span>✓ Strong</span>
        </span>
      );
    } else if (status.includes('Moderate')) {
      return (
        <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full text-xs font-bold bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
          <AlertTriangle className="h-3.5 w-3.5" />
          <span>⚠ Moderate</span>
        </span>
      );
    } else {
      return (
        <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full text-xs font-bold bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 border border-rose-300 dark:border-rose-800">
          <XCircle className="h-3.5 w-3.5" />
          <span>✗ Missing</span>
        </span>
      );
    }
  };

  return (
    <PageContainer
      title="Skill Gap Matrix"
      subtitle="Side-by-side comparison of candidate resume skills against target job description requirements."
      action={
        <button
          onClick={handleReanalyze}
          disabled={analyzing}
          className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm flex items-center space-x-2 shadow-md shadow-indigo-500/20 transition-all disabled:opacity-50"
        >
          {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          <span>Refresh Analysis</span>
        </button>
      }
    >
      {loading ? (
        <div className="p-12 text-center text-gray-400">Computing skill gap matrix...</div>
      ) : !matrixData ? (
        <div className="p-12 text-center text-gray-400">Could not generate skill matrix.</div>
      ) : (
        <div className="space-y-6">
          {/* Overall Match Header Card */}
          <div className="p-6 rounded-2xl bg-gradient-to-r from-indigo-900 via-purple-900 to-slate-900 text-white flex items-center justify-between shadow-xl">
            <div>
              <p className="text-xs uppercase font-semibold text-indigo-300 tracking-wider">Candidate Match Score</p>
              <h2 className="text-3xl font-extrabold mt-1">{matrixData.overall_match_percentage}% Overall Fit</h2>
              <p className="text-xs text-gray-300 mt-1">Based on resume technical skills vs required posting requirements.</p>
            </div>
            <div className="h-16 w-16 rounded-2xl bg-white/10 flex items-center justify-center font-bold text-2xl border border-white/20">
              {matrixData.overall_match_percentage}%
            </div>
          </div>

          {/* Skill Gap Comparison Table */}
          <div className="rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 overflow-hidden shadow-sm">
            <div className="p-4 border-b border-gray-200 dark:border-gray-800 bg-gray-50 dark:bg-gray-800/60 font-bold text-base text-gray-900 dark:text-white flex items-center space-x-2">
              <Target className="h-5 w-5 text-indigo-500" />
              <span>Skill Gap Evaluation Matrix</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-gray-600 dark:text-gray-300">
                <thead className="bg-gray-50 dark:bg-gray-800/40 text-xs font-semibold uppercase text-gray-400 border-b border-gray-200 dark:border-gray-800">
                  <tr>
                    <th className="px-6 py-4">Skill</th>
                    <th className="px-6 py-4">Status</th>
                    <th className="px-6 py-4">Importance</th>
                    <th className="px-6 py-4">Evidence</th>
                    <th className="px-6 py-4">Recommendation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200 dark:divide-gray-800">
                  {matrixData.skills_matrix.map((row, idx) => (
                    <tr key={idx} className="hover:bg-gray-50 dark:hover:bg-gray-800/40 transition-colors">
                      <td className="px-6 py-4 font-bold text-gray-900 dark:text-white">{row.skill}</td>
                      <td className="px-6 py-4">{renderStatusBadge(row.status)}</td>
                      <td className="px-6 py-4">
                        <span className={`px-2.5 py-0.5 rounded text-xs font-semibold ${
                          row.importance === 'High' ? 'bg-indigo-500/10 text-indigo-600' : 'bg-gray-500/10 text-gray-500'
                        }`}>
                          {row.importance}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-xs text-gray-600 dark:text-gray-400">{row.evidence}</td>
                      <td className="px-6 py-4 text-xs text-indigo-600 dark:text-indigo-400 font-medium">{row.recommendation}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Prioritized Learning Roadmap */}
          <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
            <h3 className="text-lg font-bold text-gray-900 dark:text-white flex items-center space-x-2">
              <Calendar className="h-5 w-5 text-purple-500" />
              <span>Prioritized Multi-Week Learning Plan</span>
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {matrixData.learning_plan.map((item, idx) => (
                <div key={idx} className="p-4 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60 space-y-2">
                  <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-purple-500/10 text-purple-600 border border-purple-500/20">
                    {item.week}
                  </span>
                  <p className="text-xs font-bold text-gray-900 dark:text-white pt-1">
                    Target Skills: {item.focus.join(', ')}
                  </p>
                  <p className="text-xs text-gray-600 dark:text-gray-400">{item.action}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </PageContainer>
  );
}
