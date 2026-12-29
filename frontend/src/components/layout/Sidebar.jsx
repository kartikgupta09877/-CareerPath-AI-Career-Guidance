import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  FileText, 
  MessageSquare, 
  UserCheck, 
  Briefcase, 
  Target, 
  HelpCircle, 
  Settings, 
  Terminal,
  ClipboardList,
  Bot
} from 'lucide-react';

export default function Sidebar() {
  const navItems = [
    { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { path: '/documents', label: 'Documents', icon: FileText },
    { path: '/chat', label: 'RAG Chat', icon: MessageSquare },
    { path: '/resume', label: 'Resume Analyzer', icon: UserCheck },
    { path: '/job-analysis', label: 'Job Analyzer', icon: Briefcase },
    { path: '/jobs', label: 'Job Discovery', icon: Briefcase },
    { path: '/applications', label: 'Application Tracker', icon: ClipboardList },
    { path: '/career-agent', label: 'AI Career Agent', icon: Bot },
    { path: '/mock-interview', label: 'Mock Interview', icon: MessageSquare },
    { path: '/skill-gap', label: 'Skill Gap Matrix', icon: Target },
    { path: '/interview', label: 'Interview Prep', icon: HelpCircle },
    { path: '/settings', label: 'Settings', icon: Settings },
    { path: '/admin', label: 'Admin Debugger', icon: Terminal },
  ];

  return (
    <aside className="w-64 border-r border-gray-200 dark:border-gray-800 bg-white/60 dark:bg-gray-900/60 backdrop-blur-md flex flex-col justify-between p-4 shrink-0 hidden md:flex">
      <div className="space-y-1">
        <p className="px-3 text-xs font-semibold text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2">
          Navigation
        </p>
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center space-x-3 px-3.5 py-2.5 rounded-xl font-medium text-sm transition-all duration-150 ${
                  isActive
                    ? 'bg-indigo-600 text-white shadow-md shadow-indigo-500/20 font-semibold'
                    : 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800/80 hover:text-gray-900 dark:hover:text-white'
                }`
              }
            >
              <Icon className="h-4 w-4" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </div>

      <div className="p-3 rounded-2xl bg-gradient-to-br from-indigo-500/10 via-purple-500/10 to-pink-500/10 border border-indigo-500/20 text-center">
        <p className="text-xs font-semibold text-indigo-600 dark:text-indigo-400">RAG Status: Active</p>
        <p className="text-[11px] text-gray-500 dark:text-gray-400 mt-1">Grounding Verification Enabled</p>
      </div>
    </aside>
  );
}
