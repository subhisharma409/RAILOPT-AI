import React from 'react';
import { useLocation, Link } from 'react-router-dom';
import { ChevronRight, Home } from 'lucide-react';

const ROUTE_LABELS = {
  '/dashboard': 'Overview Dashboard',
  '/controller': 'Section Controller',
  '/operations': 'Operations & Tracks',
  '/passengers': 'Passenger Information',
  '/optimization': 'AI Optimization',
  '/predictive-intelligence': 'Predictive ML Intelligence',
  '/maintenance': 'Maintenance Management',
  '/network': 'Railway Network',
  '/datasets': 'Data Ingestion & Quality',
  '/analytics': 'Analytics & Heatmaps',
  '/settings': 'System Settings',
};

export default function Breadcrumb() {
  const location = useLocation();
  const currentLabel = ROUTE_LABELS[location.pathname] || 'Dashboard';

  return (
    <nav className="flex items-center gap-1.5 text-xs text-slate-400 font-mono" aria-label="Breadcrumb">
      <Link
        to="/dashboard"
        className="flex items-center gap-1 hover:text-amber-400 transition-colors"
      >
        <Home className="w-3.5 h-3.5" />
        <span className="hidden sm:inline">RailOpt</span>
      </Link>
      <ChevronRight className="w-3 h-3 text-slate-600" />
      <span className="text-slate-200 font-medium truncate">{currentLabel}</span>
    </nav>
  );
}
