import React, { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { Sun, Moon, LogOut, Sparkles, Bell } from 'lucide-react';
import api from '../../api/client';

export default function Navbar() {
  const { user, logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const [notifications, setNotifications] = useState([]);
  const [showNotifications, setShowNotifications] = useState(false);
  const loadNotifications = () => api.get('/career/notifications').then((response) => setNotifications(response.data)).catch(() => {});
  useEffect(() => { if (user) loadNotifications(); }, [user]);
  const markRead = async (notification) => { if (!notification.read) { await api.patch(`/career/notifications/${notification.id}/read`); loadNotifications(); } };
  const unread = notifications.filter((notification) => !notification.read).length;

  return (
    <header className="h-16 border-b border-gray-200 dark:border-gray-800 bg-white/80 dark:bg-gray-900/80 backdrop-blur-md sticky top-0 z-30 px-6 flex items-center justify-between">
      <div className="flex items-center space-x-3">
        <div className="h-9 w-9 rounded-xl bg-gradient-to-tr from-indigo-600 via-purple-600 to-pink-500 flex items-center justify-center text-white shadow-md shadow-indigo-500/20">
          <Sparkles className="h-5 w-5" />
        </div>
        <div>
          <span className="font-bold text-lg text-gray-900 dark:text-white tracking-tight">Career<span className="text-indigo-600 dark:text-indigo-400">Path</span></span>
          <span className="ml-2 text-xs font-semibold px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">AI Placement Suite</span>
        </div>
      </div>

      <div className="flex items-center space-x-4">
        <button
          onClick={toggleTheme}
          className="p-2 rounded-lg text-gray-500 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          title="Toggle Theme"
        >
          {isDark ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
        </button>

        <div className="relative"><button onClick={() => setShowNotifications(!showNotifications)} className="relative p-2 rounded-lg text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800" title="Notifications"><Bell className="h-5 w-5" />{unread > 0 && <span className="absolute -right-0.5 -top-0.5 min-w-4 rounded-full bg-rose-500 px-1 text-[10px] text-white">{unread}</span>}</button>{showNotifications && <div className="absolute right-0 top-11 z-50 w-80 rounded-xl border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 p-3 shadow-xl"><p className="mb-2 text-xs font-bold">Notifications</p>{notifications.length === 0 ? <p className="p-3 text-xs text-gray-500">No reminders yet.</p> : notifications.slice(0, 8).map((notification) => <button key={notification.id} onClick={() => markRead(notification)} className={`w-full rounded-lg p-2 text-left text-xs ${notification.read ? 'text-gray-500' : 'bg-indigo-50 dark:bg-indigo-950/30 text-gray-900 dark:text-white'}`}><b>{notification.title}</b><p>{notification.message}</p></button>)}</div>}</div>

        {user && (
          <div className="flex items-center space-x-3 pl-3 border-l border-gray-200 dark:border-gray-800">
            <div className="flex items-center space-x-2">
              <div className="h-8 w-8 rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center font-semibold border border-indigo-500/20">
                {user.full_name?.charAt(0).toUpperCase() || 'U'}
              </div>
              <div className="hidden sm:block text-left">
                <p className="text-sm font-medium text-gray-900 dark:text-white leading-tight">{user.full_name}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400 leading-tight">{user.email}</p>
              </div>
            </div>

            <button
              onClick={logout}
              className="p-2 rounded-lg text-gray-400 hover:text-red-600 dark:hover:text-red-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
              title="Logout"
            >
              <LogOut className="h-5 w-5" />
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
