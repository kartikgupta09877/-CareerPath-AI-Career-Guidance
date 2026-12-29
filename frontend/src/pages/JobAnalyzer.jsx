import React, { useState, useEffect } from 'react';
import PageContainer from '../components/layout/PageContainer';
import api from '../api/client';
import { 
  Briefcase, 
  Sparkles, 
  CheckCircle, 
  ListChecks, 
  Code, 
  FileText,
  Loader2
} from 'lucide-react';

export default function JobAnalyzer() {
  const [jobText, setJobText] = useState('');
  const [jobTitle, setJobTitle] = useState('Software Engineer');
  const [jobData, setJobData] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  const loadLatestParsedJob = async () => {
    try {
      const res = await api.get('/jobs/parsed');
      setJobData(res.data);
    } catch (err) {
      console.error("Error loading parsed job:", err);
    } finally {
      // The page remains usable even when there is no saved analysis yet.
    }
  };

  useEffect(() => {
    loadLatestParsedJob();
  }, []);

  const handleAnalyze = async (e) => {
    e?.preventDefault();
    setAnalyzing(true);
    setError('');

    try {
      const res = await api.post('/jobs/analyze', {
        job_title: jobTitle,
        job_text: jobText
      });
      setJobData(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to analyze job description.');
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <PageContainer
      title="Job Description Analyzer"
      subtitle="Extract required skills, preferred qualifications, tech stack, and core responsibilities from target job postings."
    >
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Input Form Column */}
        <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
          <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
            <Briefcase className="h-5 w-5 text-indigo-500" />
            <span>Paste Job Description</span>
          </h3>

          {error && (
            <div className="p-3 rounded-xl bg-rose-500/20 text-rose-300 text-xs font-semibold">
              {error}
            </div>
          )}

          <form onSubmit={handleAnalyze} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-gray-400 uppercase mb-1">Target Job Title</label>
              <input
                type="text"
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 text-sm text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
                placeholder="e.g. Senior Full-Stack Engineer"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-400 uppercase mb-1">Job Description Text</label>
              <textarea
                rows={10}
                value={jobText}
                onChange={(e) => setJobText(e.target.value)}
                placeholder="Paste the full job posting, key requirements, or responsibilities here..."
                className="w-full p-3.5 rounded-xl bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 text-sm text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <button
              type="submit"
              disabled={analyzing}
              className="w-full py-3 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm flex items-center justify-center space-x-2 shadow-md shadow-indigo-500/20 transition-all disabled:opacity-50"
            >
              {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              <span>{analyzing ? 'Extracting Requirements...' : 'Analyze Posting'}</span>
            </button>
          </form>
        </div>

        {/* Results Output Column */}
        <div className="lg:col-span-2 space-y-6">
          {!jobData ? (
            <div className="p-12 text-center border-2 border-dashed border-gray-200 dark:border-gray-800 rounded-2xl space-y-3">
              <FileText className="h-10 w-10 text-gray-400 mx-auto" />
              <h3 className="text-lg font-bold text-gray-900 dark:text-white">No Job Description Analyzed</h3>
              <p className="text-xs text-gray-400 max-w-sm mx-auto">
                Paste a job description on the left and click "Analyze Posting".
              </p>
            </div>
          ) : (
            <div className="space-y-6">
              {/* Header Card */}
              <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 flex items-center justify-between">
                <div>
                  <h2 className="text-xl font-bold text-gray-900 dark:text-white">{jobData.title}</h2>
                  <p className="text-xs text-gray-400 mt-1">Experience: {jobData.experience_requirements || '0-2 years'}</p>
                </div>
                <span className="px-3 py-1 rounded-full text-xs font-semibold bg-purple-500/10 text-purple-600 border border-purple-500/20">
                  Parsed Job Spec
                </span>
              </div>

              {/* Required & Preferred Skills */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-3">
                  <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                    <CheckCircle className="h-5 w-5 text-indigo-500" />
                    <span>Required Skills</span>
                  </h3>
                  <div className="flex flex-wrap gap-2">
                    {jobData.required_skills.map((s, idx) => (
                      <span key={idx} className="px-3 py-1 rounded-lg text-xs font-semibold bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-3">
                  <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                    <ListChecks className="h-5 w-5 text-purple-500" />
                    <span>Preferred Qualifications</span>
                  </h3>
                  <div className="flex flex-wrap gap-2">
                    {jobData.preferred_skills.map((s, idx) => (
                      <span key={idx} className="px-3 py-1 rounded-lg text-xs font-semibold bg-purple-50 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Responsibilities & Technologies */}
              <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
                <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                  <Code className="h-5 w-5 text-emerald-500" />
                  <span>Key Responsibilities</span>
                </h3>
                <ul className="text-xs text-gray-700 dark:text-gray-300 space-y-2 list-disc list-inside">
                  {jobData.responsibilities.map((r, idx) => <li key={idx}>{r}</li>)}
                </ul>
              </div>
            </div>
          )}
        </div>
      </div>
    </PageContainer>
  );
}
