import React, { useEffect, useState } from 'react';
import { FileText, Loader2 } from 'lucide-react';
import PageContainer from '../components/layout/PageContainer';
import api from '../api/client';

const STATUSES = ['Saved', 'Preparing', 'Ready to Apply', 'Applied', 'Assessment', 'Interview', 'Selected', 'Rejected'];

export default function ApplicationTracker() {
  const [applications, setApplications] = useState([]);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [draft, setDraft] = useState(null);

  const load = async () => {
    try { const [apps, summary] = await Promise.all([api.get('/career/applications'), api.get('/career/applications/stats/summary')]); setApplications(apps.data); setStats(summary.data); }
    catch (requestError) { setError(requestError.response?.data?.detail || 'Unable to load applications.'); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);
  const updateStatus = async (id, status) => { try { await api.patch(`/career/applications/${id}`, { status }); await load(); } catch { setError('Unable to update status.'); } };
  const generate = async (jobId, documentType) => { try { const response = await api.post('/career/documents/generate', { job_id: jobId, document_type: documentType }); setDraft(response.data); } catch (requestError) { setError(requestError.response?.data?.detail || 'A saved, analyzed resume is required.'); } };
  const reviewAndDownload = async () => { try { await api.patch(`/career/documents/${draft.id}/review`); const response = await api.get(`/career/documents/${draft.id}/download`, { responseType: 'blob' }); const url = URL.createObjectURL(response.data); const link = document.createElement('a'); link.href = url; link.download = 'careerpath-draft.pdf'; link.click(); URL.revokeObjectURL(url); setDraft({ ...draft, status: 'Reviewed' }); } catch (requestError) { setError(requestError.response?.data?.detail || 'Unable to download PDF.'); } };
  return <PageContainer title="Application Tracker" subtitle="Track every application. Drafts require your review; CareerPath never submits applications.">
    {stats && <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6"><div className="rounded-xl border p-4"><p className="text-xs text-gray-500">Total</p><b className="text-2xl">{stats.total}</b></div><div className="rounded-xl border p-4"><p className="text-xs text-gray-500">Interviews</p><b className="text-2xl">{stats.interviews}</b></div><div className="rounded-xl border p-4"><p className="text-xs text-gray-500">Applied</p><b className="text-2xl">{stats.by_status.Applied}</b></div><div className="rounded-xl border p-4"><p className="text-xs text-gray-500">Follow-ups</p><b className="text-2xl">{stats.follow_ups}</b></div></div>}
    {error && <p className="mb-4 text-sm text-rose-500">{error}</p>}
    {draft && <section className="mb-5 rounded-2xl border border-indigo-200 bg-indigo-50 dark:bg-indigo-950/30 p-5 space-y-3"><h2 className="font-bold">Review draft before download</h2><pre className="max-h-56 overflow-auto whitespace-pre-wrap rounded-xl bg-white/70 dark:bg-black/20 p-3 text-sm">{draft.content}</pre><label className="flex gap-2 text-sm"><input type="checkbox" onChange={(event) => setDraft({ ...draft, reviewed: event.target.checked })} />I reviewed this draft and confirm it is truthful.</label><button disabled={!draft.reviewed} onClick={reviewAndDownload} className="rounded-lg bg-indigo-600 px-3 py-2 text-xs font-bold text-white disabled:opacity-50">Download reviewed PDF</button></section>}
    {loading ? <Loader2 className="animate-spin" /> : applications.length === 0 ? <div className="rounded-2xl border border-dashed p-12 text-center text-gray-500">Add a job from Job Discovery to start your tracker.</div> : <div className="space-y-3">{applications.map((application) => <article key={application.id} className="rounded-2xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-5 flex flex-col md:flex-row md:items-center gap-4"><div className="flex-1"><h2 className="font-bold">{application.job?.title || 'Deleted job'}</h2><p className="text-sm text-gray-500">{application.job?.company}</p></div><select value={application.status} onChange={(e) => updateStatus(application.id, e.target.value)} className="rounded-lg border bg-transparent p-2 text-sm">{STATUSES.map((status) => <option key={status}>{status}</option>)}</select><button onClick={() => generate(application.job_id, 'cover_letter')} className="rounded-lg border px-3 py-2 text-xs font-bold"><FileText className="inline h-4 w-4 mr-1" />Cover letter</button></article>)}</div>}
  </PageContainer>;
}
