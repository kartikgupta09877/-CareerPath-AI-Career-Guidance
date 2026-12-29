import React, { useState } from 'react';
import { Bot, Play, ShieldCheck } from 'lucide-react';
import PageContainer from '../components/layout/PageContainer';
import api from '../api/client';

export default function CareerAgent() {
  const [instruction, setInstruction] = useState('Find the best saved jobs for my profile, compare my resume, and prepare recommendations.');
  const [task, setTask] = useState(null);
  const [roadmap, setRoadmap] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const run = async (event) => { event.preventDefault(); setLoading(true); setError(''); try { const response = await api.post('/career/agent/run', { instruction, approve_saves: false }); setTask(response.data); } catch (requestError) { setError(requestError.response?.data?.detail || 'Agent task failed.'); } finally { setLoading(false); } };
  const createRoadmap = async () => { try { const response = await api.post('/career/roadmap'); setRoadmap(response.data); } catch (requestError) { setError(requestError.response?.data?.detail || 'Create a job match before generating a roadmap.'); } };
  return <PageContainer title="AI Career Agent" subtitle="Plans multi-step career work using your saved data. It never applies, emails, or shares personal data without approval.">
    <div className="max-w-4xl space-y-6"><form onSubmit={run} className="rounded-2xl border bg-white dark:bg-gray-900 p-6 space-y-4"><label className="font-bold flex gap-2"><Bot className="text-indigo-500" />What should the agent do?</label><textarea value={instruction} onChange={(e) => setInstruction(e.target.value)} rows="4" className="w-full rounded-xl border bg-transparent p-3" /><div className="flex gap-3"><button disabled={loading} className="rounded-xl bg-indigo-600 px-4 py-3 text-sm font-bold text-white"><Play className="inline h-4 w-4 mr-1" />{loading ? 'Planning…' : 'Run safe career task'}</button><button type="button" onClick={createRoadmap} className="rounded-xl border px-4 py-3 text-sm font-bold">Generate skill roadmap</button></div>{error && <p className="text-sm text-rose-500">{error}</p>}</form>{roadmap && <section className="rounded-2xl border bg-white dark:bg-gray-900 p-6"><h2 className="font-bold mb-3">{roadmap.target_role} learning roadmap</h2><div className="grid md:grid-cols-2 gap-3">{roadmap.items.map((item) => <div key={item.skill} className="rounded-xl border p-3 text-sm"><b>Week {item.week}: {item.skill}</b><p className="text-gray-500 mt-1">{item.target}</p></div>)}</div></section>}{task && <section className="rounded-2xl border bg-white dark:bg-gray-900 p-6 space-y-4"><div className="flex gap-2 font-bold"><ShieldCheck className="text-emerald-500" />{task.status}</div><ol className="list-decimal ml-5 text-sm space-y-1">{task.plan.map((step) => <li key={step}>{step}</li>)}</ol>{task.requires_approval && <p className="rounded-xl bg-amber-50 dark:bg-amber-950/30 p-3 text-sm">Review is required before any saved recommendation changes are made.</p>}<div className="space-y-2">{task.results.map((result) => <div key={result.job_id} className="rounded-xl border p-3 text-sm"><b>{result.title}</b> — {result.compatibility_score}% compatible<br /><span className="text-gray-500">Missing: {result.missing_skills.join(', ') || 'None identified'}</span></div>)}</div></section>}</div>
  </PageContainer>;
}
