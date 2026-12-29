import React, { useEffect, useState } from 'react';
import { MessageSquareText, Send } from 'lucide-react';
import PageContainer from '../components/layout/PageContainer';
import api from '../api/client';

export default function MockInterview() {
  const [jobs, setJobs] = useState([]);
  const [session, setSession] = useState(null);
  const [active, setActive] = useState(0);
  const [answer, setAnswer] = useState('');
  const [feedback, setFeedback] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => { api.post('/career/jobs/search', {}).then((response) => setJobs(response.data)).catch(() => {}); }, []);
  const start = async (event) => { event.preventDefault(); setError(''); try { const response = await api.post('/career/mock-interviews', { job_id: event.target.job_id.value || null, role: event.target.role.value || null }); setSession(response.data); setActive(0); setFeedback(null); } catch (requestError) { setError(requestError.response?.data?.detail || 'Unable to start the interview.'); } };
  const submit = async (event) => { event.preventDefault(); try { const response = await api.post(`/career/mock-interviews/${session.id}/answers`, { question_index: active, answer }); setFeedback(response.data); setAnswer(''); } catch { setError('Unable to evaluate this answer.'); } };
  return <PageContainer title="AI Mock Interview" subtitle="Practice with resume- and job-aware questions. Feedback measures relevance, completeness, and clarity.">
    <div className="max-w-3xl space-y-6">{!session ? <form onSubmit={start} className="rounded-2xl border bg-white dark:bg-gray-900 p-6 space-y-3"><input name="role" placeholder="Target role (optional)" className="w-full rounded-xl border bg-transparent p-3" /><select name="job_id" className="w-full rounded-xl border bg-transparent p-3"><option value="">Use my resume only</option>{jobs.map((job) => <option key={job.id} value={job.id}>{job.title} — {job.company}</option>)}</select><button className="rounded-xl bg-indigo-600 px-4 py-3 text-sm font-bold text-white"><MessageSquareText className="inline h-4 w-4 mr-1" />Start mock interview</button>{error && <p className="text-sm text-rose-500">{error}</p>}</form> : <section className="rounded-2xl border bg-white dark:bg-gray-900 p-6 space-y-5"><p className="text-sm text-indigo-500 font-bold">{session.role}</p><div className="flex flex-wrap gap-2">{session.questions.map((_, index) => <button key={index} onClick={() => { setActive(index); setFeedback(null); }} className={`h-8 w-8 rounded-full text-xs font-bold ${active === index ? 'bg-indigo-600 text-white' : 'border'}`}>{index + 1}</button>)}</div><h2 className="text-lg font-bold">{session.questions[active]}</h2><form onSubmit={submit} className="space-y-3"><textarea required minLength="10" value={answer} onChange={(event) => setAnswer(event.target.value)} rows="6" placeholder="Write your answer using verified experience…" className="w-full rounded-xl border bg-transparent p-3" /><button className="rounded-xl bg-indigo-600 px-4 py-3 text-sm font-bold text-white"><Send className="inline h-4 w-4 mr-1" />Evaluate answer</button></form>{feedback && <div className="rounded-xl bg-indigo-50 dark:bg-indigo-950/30 p-4 text-sm"><b>{feedback.overall_score}/100 overall</b><p className="mt-1">Relevance {feedback.relevance_score} · Completeness {feedback.completeness_score} · Clarity {feedback.clarity_score}</p><ul className="mt-2 list-disc ml-5">{feedback.feedback.map((item) => <li key={item}>{item}</li>)}</ul></div>}{error && <p className="text-sm text-rose-500">{error}</p>}</section>}</div>
  </PageContainer>;
}
