import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import PageContainer from '../components/layout/PageContainer';
import StatusBadge from '../components/ui/StatusBadge';
import api from '../api/client';
import { 
  FileText, 
  MessageSquare, 
  UserCheck, 
  Sparkles, 
  ArrowRight, 
  Upload,
  Briefcase
} from 'lucide-react';

export default function Dashboard() {
  const [stats, setStats] = useState({ documents: 0, conversations: 0, resumeParsed: false, applications: 0, interviews: 0, recommendedJobs: 0 });
  const [recentDocs, setRecentDocs] = useState([]);
  const [recentConvs, setRecentConvs] = useState([]);
  const [analytics, setAnalytics] = useState({ status_counts: {}, match_trend: [], skill_progress: { total: 0, completed: 0 }, selection_rate: 0 });

  useEffect(() => {
    const loadDashboardData = async () => {
      try {
        const [docsRes, convsRes, resumeRes, applicationRes, matchesRes, analyticsRes] = await Promise.all([
          api.get('/documents'),
          api.get('/chat/conversations'),
          api.get('/resume/parsed').catch(() => ({ data: null })),
          api.get('/career/applications/stats/summary').catch(() => ({ data: { total: 0, interviews: 0 } })),
          api.get('/career/matches').catch(() => ({ data: [] })),
          api.get('/career/analytics/dashboard').catch(() => ({ data: { status_counts: {}, match_trend: [], skill_progress: { total: 0, completed: 0 }, selection_rate: 0 } }))
        ]);

        setRecentDocs(docsRes.data.slice(0, 4));
        setRecentConvs(convsRes.data.slice(0, 4));
        setStats({
          documents: docsRes.data.length,
          conversations: convsRes.data.length,
          resumeParsed: !!resumeRes.data,
          applications: applicationRes.data.total,
          interviews: applicationRes.data.interviews,
          recommendedJobs: matchesRes.data.length,
        });
        setAnalytics(analyticsRes.data);
      } catch (err) {
        console.error("Error loading dashboard data:", err);
      } finally {
        // The dashboard can render its empty state if the initial request fails.
      }
    };
    loadDashboardData();
  }, []);

  return (
    <PageContainer
      title="Dashboard Overview"
      subtitle="Track your placement preparation, document vector indexing, and AI career tools."
      action={
        <Link
          to="/documents"
          className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm flex items-center space-x-2 shadow-md shadow-indigo-500/20 transition-all"
        >
          <Upload className="h-4 w-4" />
          <span>Upload Document</span>
        </Link>
      }
    >
      {/* Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 shadow-sm flex items-center space-x-4">
          <div className="p-3.5 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
            <FileText className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-gray-400">Total Documents</p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white mt-0.5">{stats.documents}</p>
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 shadow-sm flex items-center space-x-4">
          <div className="p-3.5 rounded-xl bg-cyan-500/10 text-cyan-600"><Briefcase className="h-6 w-6" /></div>
          <div><p className="text-xs font-semibold uppercase tracking-wider text-gray-400">Applications</p><p className="text-2xl font-bold text-gray-900 dark:text-white mt-0.5">{stats.applications}</p></div>
        </div>
        <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 shadow-sm flex items-center space-x-4">
          <div className="p-3.5 rounded-xl bg-amber-500/10 text-amber-600"><MessageSquare className="h-6 w-6" /></div>
          <div><p className="text-xs font-semibold uppercase tracking-wider text-gray-400">Interviews</p><p className="text-2xl font-bold text-gray-900 dark:text-white mt-0.5">{stats.interviews}</p></div>
        </div>
        <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 shadow-sm flex items-center space-x-4">
          <div className="p-3.5 rounded-xl bg-emerald-500/10 text-emerald-600"><Briefcase className="h-6 w-6" /></div>
          <div><p className="text-xs font-semibold uppercase tracking-wider text-gray-400">Job Matches</p><p className="text-2xl font-bold text-gray-900 dark:text-white mt-0.5">{stats.recommendedJobs}</p></div>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 shadow-sm flex items-center space-x-4">
          <div className="p-3.5 rounded-xl bg-purple-500/10 text-purple-600 dark:text-purple-400">
            <MessageSquare className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-gray-400">Conversations</p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white mt-0.5">{stats.conversations}</p>
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 shadow-sm flex items-center space-x-4">
          <div className={`p-3.5 rounded-xl ${stats.resumeParsed ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400' : 'bg-amber-500/10 text-amber-600 dark:text-amber-400'}`}>
            <UserCheck className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-gray-400">Resume Status</p>
            <p className="text-sm font-bold text-gray-900 dark:text-white mt-1">
              {stats.resumeParsed ? '✓ Analyzed & Parsed' : 'Pending Upload'}
            </p>
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 shadow-sm flex items-center space-x-4">
          <div className="p-3.5 rounded-xl bg-pink-500/10 text-pink-600 dark:text-pink-400">
            <Sparkles className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-gray-400">Grounding Engine</p>
            <p className="text-sm font-bold text-emerald-600 dark:text-emerald-400 mt-1">Strict Citations Active</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <section className="lg:col-span-2 rounded-2xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-5"><h2 className="font-bold mb-4">Application pipeline</h2><div className="space-y-3">{Object.entries(analytics.status_counts).filter(([, count]) => count > 0).map(([status, count]) => <div key={status} className="grid grid-cols-[110px_1fr_28px] items-center gap-3 text-xs"><span>{status}</span><div className="h-2 overflow-hidden rounded-full bg-gray-100 dark:bg-gray-800"><div className="h-full rounded-full bg-indigo-500" style={{ width: `${Math.min(100, (count / Math.max(1, stats.applications)) * 100)}%` }} /></div><b>{count}</b></div>)}{stats.applications === 0 && <p className="text-sm text-gray-500">Add jobs to your tracker to see application analytics.</p>}</div></section>
        <section className="rounded-2xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-5 space-y-3"><h2 className="font-bold">Career progress</h2><p className="text-sm">Selection rate: <b>{analytics.selection_rate}%</b></p><p className="text-sm">Learning targets: <b>{analytics.skill_progress.completed}/{analytics.skill_progress.total}</b></p><p className="text-xs text-gray-500">Matching trend is calculated from your saved job-match records.</p></section>
      </div>

      {/* Recommended Actions */}
      <div className="p-6 rounded-2xl bg-gradient-to-r from-indigo-900/90 via-purple-900/90 to-slate-900 border border-indigo-500/20 text-white space-y-4">
        <div className="flex items-center space-x-2">
          <Sparkles className="h-5 w-5 text-indigo-400" />
          <h2 className="text-lg font-bold">Recommended Career Actions</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Link
            to="/resume"
            className="p-4 rounded-xl bg-white/10 hover:bg-white/15 border border-white/10 transition-all flex flex-col justify-between"
          >
            <div>
              <h3 className="font-semibold text-white">1. Analyze Resume</h3>
              <p className="text-xs text-gray-300 mt-1">Extract structured skills, projects, and work experience into AI database.</p>
            </div>
            <div className="mt-3 flex items-center text-xs font-semibold text-indigo-300">
              <span>Go to Analyzer</span>
              <ArrowRight className="h-3.5 w-3.5 ml-1" />
            </div>
          </Link>

          <Link
            to="/skill-gap"
            className="p-4 rounded-xl bg-white/10 hover:bg-white/15 border border-white/10 transition-all flex flex-col justify-between"
          >
            <div>
              <h3 className="font-semibold text-white">2. Run Skill Gap Matrix</h3>
              <p className="text-xs text-gray-300 mt-1">Compare your resume against target Job Descriptions to spot missing tech.</p>
            </div>
            <div className="mt-3 flex items-center text-xs font-semibold text-indigo-300">
              <span>Compare Skills</span>
              <ArrowRight className="h-3.5 w-3.5 ml-1" />
            </div>
          </Link>

          <Link
            to="/interview"
            className="p-4 rounded-xl bg-white/10 hover:bg-white/15 border border-white/10 transition-all flex flex-col justify-between"
          >
            <div>
              <h3 className="font-semibold text-white">3. Generate Interview Prep</h3>
              <p className="text-xs text-gray-300 mt-1">Create 6 categories of document-grounded technical & behavioral questions.</p>
            </div>
            <div className="mt-3 flex items-center text-xs font-semibold text-indigo-300">
              <span>Generate Questions</span>
              <ArrowRight className="h-3.5 w-3.5 ml-1" />
            </div>
          </Link>
        </div>
      </div>

      {/* Grid: Recent Documents & Recent Conversations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Documents */}
        <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-bold text-gray-900 dark:text-white flex items-center space-x-2">
              <FileText className="h-5 w-5 text-indigo-500" />
              <span>Recent Uploaded Documents</span>
            </h3>
            <Link to="/documents" className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline">
              View All
            </Link>
          </div>

          {recentDocs.length === 0 ? (
            <div className="p-8 text-center border-2 border-dashed border-gray-200 dark:border-gray-800 rounded-xl">
              <FileText className="h-8 w-8 text-gray-400 mx-auto mb-2" />
              <p className="text-sm font-semibold text-gray-600 dark:text-gray-400">No documents uploaded yet</p>
              <p className="text-xs text-gray-400 mt-1">Upload resumes, job descriptions, DSA notes, or interview experiences.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {recentDocs.map((doc) => (
                <div key={doc.id} className="p-3.5 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60 flex items-center justify-between">
                  <div className="flex items-center space-x-3 truncate">
                    <FileText className="h-5 w-5 text-indigo-500 shrink-0" />
                    <div className="truncate">
                      <p className="text-sm font-semibold text-gray-900 dark:text-white truncate">{doc.filename}</p>
                      <p className="text-xs text-gray-400 uppercase tracking-wider mt-0.5">{doc.document_type} • {doc.chunk_count} chunks</p>
                    </div>
                  </div>
                  <StatusBadge status={doc.status} />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Conversations */}
        <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-bold text-gray-900 dark:text-white flex items-center space-x-2">
              <MessageSquare className="h-5 w-5 text-purple-500" />
              <span>Recent RAG Questions</span>
            </h3>
            <Link to="/chat" className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline">
              New Chat
            </Link>
          </div>

          {recentConvs.length === 0 ? (
            <div className="p-8 text-center border-2 border-dashed border-gray-200 dark:border-gray-800 rounded-xl">
              <MessageSquare className="h-8 w-8 text-gray-400 mx-auto mb-2" />
              <p className="text-sm font-semibold text-gray-600 dark:text-gray-400">No RAG chat history yet</p>
              <p className="text-xs text-gray-400 mt-1">Start asking grounded questions about your uploaded placement materials.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {recentConvs.map((conv) => (
                <Link
                  key={conv.id}
                  to={`/chat/${conv.id}`}
                  className="p-3.5 rounded-xl bg-gray-50 dark:bg-gray-800/60 hover:bg-gray-100 dark:hover:bg-gray-800 border border-gray-200 dark:border-gray-700/60 flex items-center justify-between transition-colors block"
                >
                  <div className="flex items-center space-x-3 truncate">
                    <MessageSquare className="h-5 w-5 text-purple-500 shrink-0" />
                    <div className="truncate">
                      <p className="text-sm font-semibold text-gray-900 dark:text-white truncate">{conv.title}</p>
                      <p className="text-xs text-gray-400 mt-0.5">{conv.message_count} messages</p>
                    </div>
                  </div>
                  <ArrowRight className="h-4 w-4 text-gray-400" />
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </PageContainer>
  );
}
