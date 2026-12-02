import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from '../components/navigation/Sidebar';
import TopNavbar from '../components/navigation/TopNavbar';

export default function AppShell() {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen bg-railway-darkest text-slate-100 flex flex-col font-sans">
      {/* Sidebar */}
      <Sidebar
        isCollapsed={isCollapsed}
        setIsCollapsed={setIsCollapsed}
        mobileOpen={mobileOpen}
        setMobileOpen={setMobileOpen}
      />

      {/* Main Content Area */}
      <div
        className={`flex-1 flex flex-col transition-all duration-300 ease-in-out ${
          isCollapsed ? 'lg:pl-20' : 'lg:pl-64'
        }`}
      >
        <TopNavbar setMobileOpen={setMobileOpen} />

        <main className="flex-1 p-4 lg:p-6 bg-control-grid overflow-y-auto">
          <Outlet />
        </main>

        {/* Global Operational Prototype Footer */}
        <footer className="px-6 py-3 border-t border-railway-border/60 bg-railway-surface/40 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500 font-mono">
          <div>
            <span>RailOpt AI Platform</span> · <span>Phase 1 Engineering Prototype</span>
          </div>
          <div className="text-[11px] text-amber-500/80">
            Advisory & Planning Mode · Human Review Required
          </div>
        </footer>
      </div>
    </div>
  );
}
