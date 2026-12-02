import React, { useState, useEffect } from 'react';
import {
  Menu,
  Search,
  Bell,
  User,
  Activity,
  Database,
  ExternalLink,
} from 'lucide-react';
import Breadcrumb from './Breadcrumb';
import StatusDot from '../common/StatusDot';
import Badge from '../common/Badge';
import { fetchHealth, fetchReadiness } from '../../services/api';

export default function TopNavbar({ setMobileOpen }) {
  const [searchQuery, setSearchQuery] = useState('');
  const [backendStatus, setBackendStatus] = useState({
    checked: false,
    healthy: false,
    dbReady: false,
    version: '0.1.0',
  });

  useEffect(() => {
    let isMounted = true;
    async function checkStatus() {
      const health = await fetchHealth();
      const ready = await fetchReadiness();
      if (isMounted) {
        setBackendStatus({
          checked: true,
          healthy: health?.status === 'healthy',
          dbReady: ready?.ready === true,
          version: health?.version || '0.1.0',
        });
      }
    }
    checkStatus();
    const interval = setInterval(checkStatus, 30000);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  return (
    <header className="h-16 px-4 lg:px-6 bg-railway-surface/80 backdrop-blur border-b border-railway-border/80 flex items-center justify-between gap-4 sticky top-0 z-30">
      {/* Left: Mobile trigger & Breadcrumbs */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={() => setMobileOpen(true)}
          className="p-2 -ml-2 rounded text-slate-400 hover:text-white hover:bg-railway-card lg:hidden"
          aria-label="Open mobile menu"
        >
          <Menu className="w-5 h-5" />
        </button>
        <Breadcrumb />
      </div>

      {/* Middle: Search Bar */}
      <div className="hidden md:flex items-center flex-1 max-w-md mx-4">
        <div className="relative w-full">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search trains, stations (e.g. NDLS), track blocks..."
            className="w-full bg-railway-base/80 border border-railway-border/80 rounded-md py-1.5 pl-9 pr-3 text-xs font-mono text-slate-200 placeholder-slate-500 focus:outline-none focus:border-amber-500/80 focus:ring-1 focus:ring-amber-500/40"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-xs text-slate-500 hover:text-slate-300"
            >
              ×
            </button>
          )}
        </div>
      </div>

      {/* Right: Environment, Backend Health & Profile */}
      <div className="flex items-center gap-2.5 sm:gap-3 shrink-0">
        {/* Environment Badge */}
        <div className="hidden sm:flex items-center gap-1.5 px-2 py-1 rounded bg-slate-900 border border-slate-700/80 text-[11px] font-mono">
          <span className="text-slate-400">ENV:</span>
          <span className="text-amber-400 font-bold">LOCAL PROTOTYPE</span>
        </div>

        {/* Backend API Connectivity Indicator */}
        <div
          className={`flex items-center gap-1.5 px-2 py-1 rounded border text-[11px] font-mono transition-colors ${
            backendStatus.healthy
              ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-300'
              : 'bg-slate-900 border-slate-700 text-slate-400'
          }`}
          title={
            backendStatus.healthy
              ? `Backend API Connected (v${backendStatus.version})${
                  backendStatus.dbReady ? ' | DB Ready' : ''
                }`
              : 'Backend API Offline (Run `uvicorn backend.app.main:app` to connect)'
          }
        >
          <StatusDot
            status={backendStatus.healthy ? 'emerald' : 'slate'}
            pulse={backendStatus.healthy}
            size="xs"
          />
          <span className="hidden sm:inline">
            {backendStatus.healthy ? 'API 200 OK' : 'API STANDBY'}
          </span>
        </div>

        {/* Notifications Placeholder */}
        <button
          className="relative p-2 rounded text-slate-400 hover:text-slate-100 hover:bg-railway-card transition-colors"
          title="Operational alerts"
          aria-label="Operational alerts"
        >
          <Bell className="w-4 h-4" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-amber-500 ring-2 ring-railway-surface" />
        </button>

        {/* User Profile Area */}
        <div className="flex items-center gap-2 pl-2 border-l border-railway-border/80">
          <div className="w-7 h-7 rounded-full bg-railway-card border border-amber-500/40 flex items-center justify-center text-amber-400">
            <User className="w-4 h-4" />
          </div>
          <div className="hidden xl:flex flex-col text-left">
            <span className="text-xs font-semibold text-slate-200 leading-tight">
              Section Controller
            </span>
            <span className="text-[10px] text-slate-400 font-mono leading-tight">
              Zone 04 · Active
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
