import React, { useEffect, useState } from 'react';
import PageContainer from '../components/layout/PageContainer';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { Sun, Moon, Cpu, User } from 'lucide-react';
import api from '../api/client';

export default function Settings() {
  const { user } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const [profile, setProfile] = useState({ target_roles: [], preferred_locations: [], experience_level: '', employment_types: [], skills: [], salary_expectation: '', email_notifications: false, in_app_notifications: true });
  const [profileMessage, setProfileMessage] = useState('');
  useEffect(() => { api.get('/career/profile').then((response) => setProfile(response.data)).catch(() => setProfileMessage('Unable to load career preferences.')); }, []);
  const saveProfile = async (event) => { event.preventDefault(); try { const response = await api.put('/career/profile', profile); setProfile(response.data); setProfileMessage('Career preferences saved.'); } catch { setProfileMessage('Unable to save preferences.'); } };

  return (
    <PageContainer
      title="Application Settings"
      subtitle="Configure vector database parameters, AI provider models, and user preferences."
    >
      <div className="max-w-4xl space-y-6">
        {/* User Account Settings */}
        <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
          <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
            <User className="h-5 w-5 text-indigo-500" />
            <span>Profile Information</span>
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            <div>
              <p className="text-xs text-gray-400 font-semibold">Full Name</p>
              <p className="font-bold text-gray-900 dark:text-white mt-1">{user?.full_name}</p>
            </div>
            <div>
              <p className="text-xs text-gray-400 font-semibold">Email Address</p>
              <p className="font-bold text-gray-900 dark:text-white mt-1">{user?.email}</p>
            </div>
          </div>
        </div>

        <form onSubmit={saveProfile} className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
          <h3 className="text-base font-bold text-gray-900 dark:text-white">Career preferences</h3>
          <p className="text-xs text-gray-400">Used to guide your job-discovery and matching workflow. Separate multiple values with commas.</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4"><input value={profile.target_roles.join(', ')} onChange={(e) => setProfile({ ...profile, target_roles: e.target.value.split(',').map((value) => value.trim()).filter(Boolean) })} placeholder="Target roles, e.g. Python Developer" className="rounded-xl border bg-transparent p-3 text-sm" /><input value={profile.preferred_locations.join(', ')} onChange={(e) => setProfile({ ...profile, preferred_locations: e.target.value.split(',').map((value) => value.trim()).filter(Boolean) })} placeholder="Preferred locations" className="rounded-xl border bg-transparent p-3 text-sm" /><input value={profile.experience_level || ''} onChange={(e) => setProfile({ ...profile, experience_level: e.target.value })} placeholder="Experience level" className="rounded-xl border bg-transparent p-3 text-sm" /><input value={profile.employment_types.join(', ')} onChange={(e) => setProfile({ ...profile, employment_types: e.target.value.split(',').map((value) => value.trim()).filter(Boolean) })} placeholder="Employment types" className="rounded-xl border bg-transparent p-3 text-sm" /><input value={profile.skills.join(', ')} onChange={(e) => setProfile({ ...profile, skills: e.target.value.split(',').map((value) => value.trim()).filter(Boolean) })} placeholder="Skills you want to develop" className="rounded-xl border bg-transparent p-3 text-sm" /><input value={profile.salary_expectation || ''} onChange={(e) => setProfile({ ...profile, salary_expectation: e.target.value })} placeholder="Salary expectation (optional)" className="rounded-xl border bg-transparent p-3 text-sm" /></div>
          <div className="flex flex-wrap gap-5 text-sm"><label className="flex gap-2"><input type="checkbox" checked={profile.in_app_notifications} onChange={(e) => setProfile({ ...profile, in_app_notifications: e.target.checked })} />In-app reminders</label><label className="flex gap-2"><input type="checkbox" checked={profile.email_notifications} onChange={(e) => setProfile({ ...profile, email_notifications: e.target.checked })} />Email reminders (requires SMTP)</label></div>
          <button className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-bold text-white">Save preferences</button>{profileMessage && <span className="ml-3 text-xs text-gray-500">{profileMessage}</span>}
        </form>

        {/* Theme Settings */}
        <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-3 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
              {isDark ? <Moon className="h-5 w-5" /> : <Sun className="h-5 w-5" />}
            </div>
            <div>
              <h3 className="text-base font-bold text-gray-900 dark:text-white">Interface Theme</h3>
              <p className="text-xs text-gray-400">Currently using {isDark ? 'Dark Mode' : 'Light Mode'}</p>
            </div>
          </div>
          <button
            onClick={toggleTheme}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-xs transition-all"
          >
            Toggle {isDark ? 'Light Mode' : 'Dark Mode'}
          </button>
        </div>

        {/* Vector DB & AI Configuration */}
        <div className="p-6 rounded-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 space-y-4">
          <h3 className="text-base font-bold text-gray-900 dark:text-white flex items-center space-x-2">
            <Cpu className="h-5 w-5 text-purple-500" />
            <span>AI Pipeline Configuration</span>
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="p-3.5 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60">
              <p className="font-bold text-gray-900 dark:text-white">Vector DB Engine</p>
              <p className="text-gray-400 mt-1">Qdrant Client (In-Memory / Remote cluster)</p>
            </div>
            <div className="p-3.5 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60">
              <p className="font-bold text-gray-900 dark:text-white">Embedding Model</p>
              <p className="text-gray-400 mt-1">SentenceTransformers (all-MiniLM-L6-v2) / Gemini</p>
            </div>
            <div className="p-3.5 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60">
              <p className="font-bold text-gray-900 dark:text-white">Agentic Orchestration</p>
              <p className="text-gray-400 mt-1">LangGraph Compiled Graph Workflow</p>
            </div>
            <div className="p-3.5 rounded-xl bg-gray-50 dark:bg-gray-800/60 border border-gray-200 dark:border-gray-700/60">
              <p className="font-bold text-gray-900 dark:text-white">Authentication</p>
              <p className="text-gray-400 mt-1">JWT Access Tokens (HS256)</p>
            </div>
          </div>
        </div>
      </div>
    </PageContainer>
  );
}
