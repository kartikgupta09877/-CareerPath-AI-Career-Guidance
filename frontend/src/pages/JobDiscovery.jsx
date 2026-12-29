import React, { useEffect, useState } from 'react';
import { Briefcase, Loader2, Plus, RefreshCw, Sparkles } from 'lucide-react';
import PageContainer from '../components/layout/PageContainer';
import api from '../api/client';

export default function JobDiscovery() {
  const [jobs, setJobs] = useState([]);
  const [form, setForm] = useState({ title: '', company: '', description: '', location: '', application_url: '' });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [matches, setMatches] = useState({});

  const loadJobs = async () => {
    try {
      const response = await api.post('/career/jobs/search', {});
      setJobs(response.data);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to load saved jobs.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadJobs(); }, []);

  const saveJob = async (event) => {
    event.preventDefault();
    setSaving(true); setError('');
    try {
      await api.post('/career/jobs', form);
      setForm({ title: '', company: '', description: '', location: '', application_url: '' });
      await loadJobs();
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to save this job.');
    } finally { setSaving(false); }
  };

  const discover = async () => {
    setSaving(true); setError('');
    try { await api.post('/career/jobs/discover'); await loadJobs(); }
    catch (requestError) { setError(requestError.response?.data?.detail || 'Job discovery failed.'); }
    finally { setSaving(false); }
  };

  const createMatch = async (jobId) => {
    try {
      const response = await api.post(`/career/jobs/${jobId}/match`);
      setMatches((current) => ({ ...current, [jobId]: response.data }));
    } catch (requestError) { setError(requestError.response?.data?.detail || 'Analyze a resume before matching a job.'); }
  };

  const saveApplication = async (jobId) => {
    try { await api.post('/career/applications', { job_id: jobId }); await loadJobs(); }
    catch (requestError) { setError(requestError.response?.data?.detail || 'Unable to add this job to your tracker.'); }
  };

  return <PageContainer title="Job Discovery" subtitle="Save jobs manually or import listings from an authorized job feed. No job-site scraping is used.">
    <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
      <form onSubmit={saveJob} className="xl:col-span-1 rounded-2xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-5 space-y-3">
        <h2 className="font-bold text-gray-900 dark:text-white flex gap-2"><Plus className="h-5 w-5 text-indigo-500" />Save a job</h2>
        <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Job title" className="w-full rounded-xl border p-3 bg-transparent" />
        <input required value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} placeholder="Company" className="w-full rounded-xl border p-3 bg-transparent" />
        <input value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="Location (optional)" className="w-full rounded-xl border p-3 bg-transparent" />
        <input value={form.application_url} onChange={(e) => setForm({ ...form, application_url: e.target.value })} placeholder="Application URL (optional)" className="w-full rounded-xl border p-3 bg-transparent" />
        <textarea required minLength="20" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Paste the authentic job description" rows="7" className="w-full rounded-xl border p-3 bg-transparent" />
        <button disabled={saving} className="w-full rounded-xl bg-indigo-600 py-3 text-sm font-bold text-white disabled:opacity-50">{saving ? 'Saving…' : 'Save job'}</button>
        <button type="button" onClick={discover} disabled={saving} className="w-full rounded-xl border border-indigo-300 py-3 text-sm font-bold text-indigo-600 disabled:opacity-50 flex justify-center gap-2"><RefreshCw className="h-4 w-4" />Discover from authorized feed</button>
        {error && <p className="text-xs text-rose-500">{error}</p>}
      </form>
      <section className="xl:col-span-2 space-y-4">
        {loading ? <div className="p-12 text-center"><Loader2 className="inline animate-spin" /></div> : jobs.length === 0 ? <div className="p-12 rounded-2xl border border-dashed text-center text-gray-500">No saved jobs yet. Add a real job description to begin matching.</div> : jobs.map((job) => {
          const match = matches[job.id];
          return <article key={job.id} className="rounded-2xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-5 space-y-3">
            <div className="flex justify-between gap-4"><div><h2 className="font-bold text-gray-900 dark:text-white">{job.title}</h2><p className="text-sm text-gray-500">{job.company} {job.location && `• ${job.location}`}</p></div><Briefcase className="text-indigo-500" /></div>
            <p className="text-sm text-gray-600 dark:text-gray-300 line-clamp-3">{job.description}</p>
            <div className="flex flex-wrap gap-2">{job.required_skills.map((skill) => <span key={skill} className="rounded-full bg-indigo-50 dark:bg-indigo-950 px-2 py-1 text-xs text-indigo-600">{skill}</span>)}</div>
            <div className="flex flex-wrap gap-2"><button onClick={() => createMatch(job.id)} className="rounded-lg bg-indigo-600 px-3 py-2 text-xs font-bold text-white"><Sparkles className="inline h-3.5 w-3.5 mr-1" />Match resume</button><button onClick={() => saveApplication(job.id)} className="rounded-lg border px-3 py-2 text-xs font-bold">Add to tracker</button>{job.application_url && <a className="rounded-lg border px-3 py-2 text-xs font-bold" href={job.application_url} target="_blank" rel="noreferrer">Application link</a>}</div>
            {match && <div className="rounded-xl bg-emerald-50 dark:bg-emerald-950/30 p-3 text-sm"><b>{match.compatibility_score}% match</b> · Matches: {match.matching_skills.join(', ') || 'none'} · Missing: {match.missing_skills.join(', ') || 'none'}</div>}
          </article>;
        })}
      </section>
    </div>
  </PageContainer>;
}
