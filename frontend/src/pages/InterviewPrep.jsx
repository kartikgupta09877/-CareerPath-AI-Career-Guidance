import React, { useState, useEffect } from 'react';
import PageContainer from '../components/layout/PageContainer';
import CitationBadge from '../components/chat/CitationBadge';
import api from '../api/client';
import { 
  Sparkles, 
  Loader2
} from 'lucide-react';

export default function InterviewPrep() {
  const [prepData, setPrepData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState('All');

  const categories = ['All', 'HR questions', 'Technical questions', 'Project questions', 'DSA questions', 'CS fundamentals', 'Behavioral questions'];

  const loadInterviewPrep = async () => {
    try {
      const res = await api.post('/interview/generate', {});
      setPrepData(res.data);
    } catch (err) {
      console.error("Error loading interview prep:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInterviewPrep();
  }, []);

  const handleRegenerate = async () => {
    setGenerating(true);
    try {
      const res = await api.post('/interview/generate', {});
      setPrepData(res.data);
    } catch (err) {
      console.error("Failed to generate interview prep:", err);
    } finally {
      setGenerating(false);
    }
  };

  const filteredQuestions = prepData
    ? selectedCategory === 'All'
      ? prepData.questions
      : prepData.questions.filter(q => q.category === selectedCategory)
    : [];

  return (
    <PageContainer
      title="Interview Preparation Engine"
      subtitle="AI-generated interview questions across 6 key placement categories, grounded in your uploaded documents."
      action={
        <button
          onClick={handleRegenerate}
          disabled={generating}
          className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm flex items-center space-x-2 shadow-md shadow-indigo-500/20 transition-all disabled:opacity-50"
        >
          {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          <span>Generate New Set</span>
        </button>
      }
    >
      {/* Category Pills Bar */}
      <div className="flex items-center space-x-2 overflow-x-auto pb-2">
        {categories.map((cat) => (
          <button
            key={cat}
            onClick={() => setSelectedCategory(cat)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition-all ${
              selectedCategory === cat
                ? 'bg-indigo-600 text-white shadow-md shadow-indigo-500/20'
                : 'bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="p-12 text-center text-gray-400">Retrieving vector chunks and formulating grounded questions...</div>
      ) : !prepData ? (
        <div className="p-12 text-center text-gray-400">Could not generate interview prep questions.</div>
      ) : (
        <div className="space-y-6">
          {/* Preparation Tips Box */}
          <div className="p-6 rounded-2xl bg-gradient-to-r from-purple-900/80 to-indigo-900/80 border border-purple-500/20 text-white space-y-2">
            <h3 className="font-bold text-base flex items-center space-x-2">
              <Sparkles className="h-5 w-5 text-purple-300" />
              <span>Placement Preparation Strategy</span>
            </h3>
            <ul className="text-xs text-gray-200 space-y-1 list-disc list-inside">
              {prepData.preparation_tips.map((tip, idx) => <li key={idx}>{tip}</li>)}
            </ul>
          </div>

          {/* Grounded Questions List */}
          <div className="space-y-4">
            {filteredQuestions.map((q, idx) => (
              <div
                key={idx}
                className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-3 shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <span className="px-3 py-1 rounded-full text-xs font-bold bg-indigo-500/10 text-indigo-600 border border-indigo-500/20">
                    {q.category}
                  </span>
                  <span className="text-xs text-gray-400 font-mono">Q#{idx + 1}</span>
                </div>

                <h4 className="text-base font-bold text-gray-900 dark:text-white leading-snug">
                  {q.question}
                </h4>

                <div className="p-4 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60 space-y-1">
                  <p className="text-xs font-bold text-indigo-600 dark:text-indigo-400 uppercase tracking-wider">
                    Ideal Answer Strategy
                  </p>
                  <p className="text-xs text-gray-700 dark:text-gray-300 leading-relaxed">
                    {q.answer_guidance}
                  </p>
                </div>

                {q.source_citation && (
                  <CitationBadge citations={[q.source_citation]} />
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </PageContainer>
  );
}
