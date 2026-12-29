import React, { useState, useEffect } from 'react';
import PageContainer from '../components/layout/PageContainer';
import api from '../api/client';
import { 
  UserCheck, 
  Sparkles, 
  BookOpen, 
  Briefcase, 
  Code, 
  Award, 
  Trophy,
  Loader2,
  FileText
} from 'lucide-react';

export default function ResumeAnalyzer() {
  const [resumeData, setResumeData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  const loadParsedResume = async () => {
    try {
      const res = await api.get('/resume/parsed');
      setResumeData(res.data);
    } catch (err) {
      console.error("Error loading parsed resume:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadParsedResume();
  }, []);

  const handleAnalyze = async () => {
    setAnalyzing(true);
    setError('');
    try {
      const res = await api.post('/resume/analyze');
      setResumeData(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to analyze resume. Please upload a resume first.');
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <PageContainer
      title="Resume AI Analyzer"
      subtitle="Extract structured skills, technologies, experience, education, and achievements from your uploaded resume."
      action={
        <button
          onClick={handleAnalyze}
          disabled={analyzing}
          className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm flex items-center space-x-2 shadow-md shadow-indigo-500/20 transition-all disabled:opacity-50"
        >
          {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          <span>{analyzing ? 'Extracting Metadata...' : 'Analyze Resume'}</span>
        </button>
      }
    >
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/20 border border-rose-500/30 text-rose-300 text-sm font-semibold">
          {error}
        </div>
      )}

      {loading ? (
        <div className="p-12 text-center text-gray-400">Loading resume analysis...</div>
      ) : !resumeData ? (
        <div className="p-12 text-center border-2 border-dashed border-gray-200 dark:border-gray-800 rounded-2xl space-y-3">
          <UserCheck className="h-10 w-10 text-gray-400 mx-auto" />
          <h3 className="text-lg font-bold text-gray-900 dark:text-white">No Resume Analyzed Yet</h3>
          <p className="text-xs text-gray-400 max-w-sm mx-auto">
            Upload your resume PDF/DOCX in the Documents section, then click "Analyze Resume" above.
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Header Card */}
          <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="h-10 w-10 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center font-bold">
                <FileText className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-gray-900 dark:text-white">{resumeData.filename}</h2>
                <p className="text-xs text-gray-400">Extracted & Structured by AI Parser</p>
              </div>
            </div>
            <span className="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-600 border border-emerald-500/20">
              Active Resume Profile
            </span>
          </div>

          {/* Skills & Technologies */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
              <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                <Code className="h-5 w-5 text-indigo-500" />
                <span>Extracted Technologies</span>
              </h3>
              <div className="flex flex-wrap gap-2">
                {resumeData.technologies.map((t, idx) => (
                  <span key={idx} className="px-3 py-1 rounded-lg text-xs font-semibold bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                    {t}
                  </span>
                ))}
              </div>
            </div>

            <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
              <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                <Sparkles className="h-5 w-5 text-purple-500" />
                <span>Core Competencies & Skills</span>
              </h3>
              <div className="flex flex-wrap gap-2">
                {resumeData.skills.map((s, idx) => (
                  <span key={idx} className="px-3 py-1 rounded-lg text-xs font-semibold bg-purple-50 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800">
                    {s}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Experience & Projects */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Experience */}
            <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
              <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                <Briefcase className="h-5 w-5 text-blue-500" />
                <span>Work Experience</span>
              </h3>
              <div className="space-y-4">
                {resumeData.experience.map((exp, idx) => (
                  <div key={idx} className="p-4 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60 space-y-2">
                    <div className="flex justify-between items-start">
                      <h4 className="font-bold text-gray-900 dark:text-white text-sm">{exp.role}</h4>
                      <span className="text-xs text-gray-400 font-mono">{exp.duration}</span>
                    </div>
                    <p className="text-xs font-semibold text-indigo-600 dark:text-indigo-400">{exp.company}</p>
                    {exp.highlights && (
                      <ul className="text-xs text-gray-600 dark:text-gray-300 list-disc list-inside space-y-1 mt-2">
                        {exp.highlights.map((h, i) => <li key={i}>{h}</li>)}
                      </ul>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Projects */}
            <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
              <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                <BookOpen className="h-5 w-5 text-emerald-500" />
                <span>Key Projects</span>
              </h3>
              <div className="space-y-4">
                {resumeData.projects.map((proj, idx) => (
                  <div key={idx} className="p-4 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60 space-y-2">
                    <h4 className="font-bold text-gray-900 dark:text-white text-sm">{proj.name}</h4>
                    <p className="text-xs text-gray-600 dark:text-gray-300 leading-relaxed">{proj.description}</p>
                    {proj.tech_stack && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {proj.tech_stack.map((t, i) => (
                          <span key={i} className="px-2 py-0.5 rounded text-[10px] font-semibold bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300">
                            {t}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Education, Certifications & Achievements */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-3">
              <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                <BookOpen className="h-5 w-5 text-indigo-500" />
                <span>Education</span>
              </h3>
              {resumeData.education.map((edu, idx) => (
                <div key={idx} className="text-xs text-gray-700 dark:text-gray-300 space-y-1">
                  <p className="font-bold text-gray-900 dark:text-white">{edu.degree}</p>
                  <p className="text-gray-500">{edu.institution} ({edu.year})</p>
                </div>
              ))}
            </div>

            <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-3">
              <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                <Award className="h-5 w-5 text-amber-500" />
                <span>Certifications</span>
              </h3>
              <ul className="text-xs text-gray-700 dark:text-gray-300 space-y-1 list-disc list-inside">
                {resumeData.certifications.map((c, idx) => <li key={idx}>{c}</li>)}
              </ul>
            </div>

            <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-3">
              <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
                <Trophy className="h-5 w-5 text-pink-500" />
                <span>Achievements</span>
              </h3>
              <ul className="text-xs text-gray-700 dark:text-gray-300 space-y-1 list-disc list-inside">
                {resumeData.achievements.map((a, idx) => <li key={idx}>{a}</li>)}
              </ul>
            </div>
          </div>
        </div>
      )}
    </PageContainer>
  );
}
