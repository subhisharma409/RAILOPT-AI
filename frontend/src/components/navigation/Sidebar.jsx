import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  ShieldAlert,
  Activity,
  Users,
  Cpu,
  Wrench,
  Network,
  BarChart3,
  Settings,
  Database,
  BrainCircuit,
  ChevronLeft,
  ChevronRight,
  Train,
  X,
} from 'lucide-react';

export const NAV_ITEMS = [
  { path: '/dashboard', label: 'Overview', icon: LayoutDashboard },
  { path: '/controller', label: 'Section Controller', icon: ShieldAlert },
  { path: '/operations', label: 'Operations', icon: Activity },
  { path: '/passengers', label: 'Passenger Info', icon: Users },
  { path: '/optimization', label: 'AI Optimization', icon: Cpu },
  { path: '/predictive-intelligence', label: 'Predictive ML', icon: BrainCircuit },
  { path: '/maintenance', label: 'Maintenance Mgmt', icon: Wrench },
  { path: '/network', label: 'Railway Network', icon: Network },
  { path: '/datasets', label: 'Data Ingestion', icon: Database },
  { path: '/analytics', label: 'Analytics', icon: BarChart3 },
  { path: '/settings', label: 'Settings', icon: Settings },
];

export default function Sidebar({
  isCollapsed,
  setIsCollapsed,
  mobileOpen,
  setMobileOpen,
}) {
  return (
    <>
      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-black/70 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setMobileOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar Container */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 flex flex-col bg-railway-base border-r border-railway-border/80 transition-all duration-300 ease-in-out ${
          isCollapsed ? 'w-20' : 'w-64'
        } ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Logo & Brand Header */}
        <div className="h-16 px-4 flex items-center justify-between border-b border-railway-border/80 bg-railway-surface/50">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-amber-500 to-amber-700 flex items-center justify-center text-slate-950 font-black shadow-lg shadow-amber-500/20 shrink-0">
              <Train className="w-6 h-6 stroke-[2.5]" />
            </div>
            {!isCollapsed && (
              <div className="flex flex-col min-w-0">
                <span className="font-extrabold text-base tracking-wider text-white font-mono flex items-center gap-1.5">
                  RAILOPT <span className="text-amber-400 font-black">AI</span>
                </span>
                <span className="text-[10px] text-slate-400 tracking-widest font-mono uppercase truncate">
                  Decision Support
                </span>
              </div>
            )}
          </div>

          {/* Mobile Close Button */}
          <button
            onClick={() => setMobileOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-railway-surface lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation Items List */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `group relative flex items-center gap-3 px-3 py-2.5 rounded-md text-xs md:text-sm font-medium transition-all duration-150 outline-none focus:ring-1 focus:ring-amber-400 ${
                    isActive
                      ? 'bg-railway-surface text-amber-300 shadow-sm border border-amber-500/30 font-semibold'
                      : 'text-slate-400 hover:text-slate-100 hover:bg-railway-surface/60'
                  } ${isCollapsed ? 'justify-center px-0' : ''}`
                }
                title={isCollapsed ? item.label : undefined}
              >
                {({ isActive }) => (
                  <>
                    {isActive && (
                      <span className="absolute left-0 top-1.5 bottom-1.5 w-1 bg-amber-400 rounded-r" />
                    )}
                    <Icon
                      className={`w-5 h-5 shrink-0 transition-colors ${
                        isActive
                          ? 'text-amber-400'
                          : 'text-slate-400 group-hover:text-slate-200'
                      }`}
                    />
                    {!isCollapsed && <span className="truncate">{item.label}</span>}
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        {/* Safety Boundary Banner (Sidebar footer) */}
        {!isCollapsed ? (
          <div className="p-3 mx-3 mb-3 rounded border border-railway-border/60 bg-railway-surface/40 text-[11px] text-slate-400 font-mono">
            <div className="text-amber-400 font-semibold tracking-wider text-[10px] uppercase mb-0.5">
              Safety Boundary
            </div>
            <p className="line-clamp-2 text-slate-400 text-[10px] leading-tight">
              Advisory decision-support platform. Human controller authorization required.
            </p>
          </div>
        ) : null}

        {/* Desktop Collapse Toggle */}
        <div className="p-3 border-t border-railway-border/80 hidden lg:flex justify-end">
          <button
            onClick={() => setIsCollapsed(!isCollapsed)}
            className="w-full flex items-center justify-center py-2 px-3 rounded text-slate-400 hover:text-white hover:bg-railway-surface text-xs font-mono transition-colors"
            title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {isCollapsed ? (
              <ChevronRight className="w-4 h-4" />
            ) : (
              <div className="flex items-center gap-2">
                <ChevronLeft className="w-4 h-4" />
                <span>Collapse</span>
              </div>
            )}
          </button>
        </div>
      </aside>
    </>
  );
}
