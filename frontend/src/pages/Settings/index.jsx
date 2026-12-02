import React, { useState, useEffect } from 'react';
import {
  Settings as SettingsIcon,
  Shield,
  Server,
  Database,
  Moon,
  Monitor,
  CheckCircle2,
  RefreshCw,
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import { fetchSystemInfo, fetchReadiness } from '../../services/api';

export default function Settings() {
  const [systemInfo, setSystemInfo] = useState(null);
  const [readiness, setReadiness] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [theme, setTheme] = useState('dark');
  const [notificationsEnabled, setNotificationsEnabled] = useState(true);

  async function loadMetadata() {
    setIsLoading(true);
    const info = await fetchSystemInfo();
    const ready = await fetchReadiness();
    setSystemInfo(info);
    setReadiness(ready);
    setIsLoading(false);
  }

  useEffect(() => {
    loadMetadata();
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="System Settings & Infrastructure"
        description="Application preferences, environment parameters, API connectivity, and safety boundary configuration."
        badgeText="CONTROL PANEL"
        badgeVariant="slate"
        actions={
          <Button
            variant="outline"
            size="sm"
            onClick={loadMetadata}
            disabled={isLoading}
            icon={RefreshCw}
          >
            {isLoading ? 'Checking...' : 'Refresh Status'}
          </Button>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Application Preferences */}
        <Card
          title="Application Preferences"
          subtitle="Appearance, notifications, and telemetry refresh rate"
          icon={SettingsIcon}
        >
          <div className="space-y-4 text-xs font-mono">
            <div>
              <label className="text-slate-400 block mb-1.5">Theme Palette:</label>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setTheme('dark')}
                  className={`flex items-center justify-center gap-2 p-2.5 rounded border transition-colors ${
                    theme === 'dark'
                      ? 'border-amber-500 bg-railway-card text-amber-400 font-semibold'
                      : 'border-railway-border bg-railway-darkest text-slate-400'
                  }`}
                >
                  <Moon className="w-4 h-4" />
                  <span>Industrial Dark (Active)</span>
                </button>
                <button
                  type="button"
                  disabled
                  className="flex items-center justify-center gap-2 p-2.5 rounded border border-railway-border/40 bg-railway-darkest text-slate-600 cursor-not-allowed"
                  title="Dark theme standard in railway control rooms"
                >
                  <Monitor className="w-4 h-4" />
                  <span>Control Light (Locked)</span>
                </button>
              </div>
            </div>

            <div className="border-t border-railway-border/60 pt-3">
              <label className="flex items-center justify-between text-slate-300 cursor-pointer">
                <span>Sound & Visual Alerts for Urgent Block Requests</span>
                <input
                  type="checkbox"
                  checked={notificationsEnabled}
                  onChange={(e) => setNotificationsEnabled(e.target.checked)}
                  className="accent-amber-500 w-4 h-4"
                />
              </label>
            </div>

            <div className="border-t border-railway-border/60 pt-3">
              <div className="flex items-center justify-between text-slate-300">
                <span>Telemetry Ingestion Refresh:</span>
                <span className="text-amber-400 font-semibold">30 Seconds</span>
              </div>
            </div>
          </div>
        </Card>

        {/* Backend Environment & System Profile */}
        <Card
          title="Backend System Profile & Diagnostics"
          subtitle="FastAPI server metadata and database telemetry"
          icon={Server}
          action={
            <Badge
              variant={readiness?.ready ? 'emerald' : 'amber'}
              size="xs"
            >
              {readiness?.ready ? 'OPERATIONAL' : 'LOCAL DEV STANDBY'}
            </Badge>
          }
        >
          <div className="space-y-3 font-mono text-xs">
            <div className="flex justify-between p-2 rounded bg-railway-card border border-railway-border">
              <span className="text-slate-400">Project Name:</span>
              <span className="text-white font-semibold">
                {systemInfo?.project_name || 'RailOpt AI'}
              </span>
            </div>
            <div className="flex justify-between p-2 rounded bg-railway-card border border-railway-border">
              <span className="text-slate-400">Release Version:</span>
              <span className="text-amber-400 font-semibold">
                v{systemInfo?.version || '0.1.0'} (Phase 1)
              </span>
            </div>
            <div className="flex justify-between p-2 rounded bg-railway-card border border-railway-border">
              <span className="text-slate-400">Deployment Environment:</span>
              <span className="text-slate-200">
                {systemInfo?.environment || 'development'}
              </span>
            </div>
            <div className="flex justify-between p-2 rounded bg-railway-card border border-railway-border">
              <span className="text-slate-400">API Gateway Prefix:</span>
              <span className="text-slate-200">
                {systemInfo?.api_prefix || '/api/v1'}
              </span>
            </div>
            <div className="flex justify-between p-2 rounded bg-railway-card border border-railway-border">
              <span className="text-slate-400">Database Dialect:</span>
              <span className="text-slate-200">
                {readiness?.database?.dialect || 'sqlite / postgresql'}
              </span>
            </div>
            <div className="flex justify-between p-2 rounded bg-railway-card border border-railway-border">
              <span className="text-slate-400">OpenAPI Documentation:</span>
              <a
                href="http://localhost:8000/docs"
                target="_blank"
                rel="noreferrer"
                className="text-amber-400 underline hover:text-amber-300"
              >
                /docs (Swagger UI)
              </a>
            </div>
          </div>
        </Card>

        {/* Safety Boundary Policy */}
        <Card
          title="Safety Boundary & Operational Standards"
          subtitle="Non-negotiable architectural boundaries"
          icon={Shield}
          className="lg:col-span-2"
        >
          <div className="p-4 rounded bg-amber-950/20 border border-amber-900/60 text-xs font-mono space-y-2">
            <div className="text-amber-300 font-bold uppercase tracking-wider flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-amber-400" />
              Statutory System Boundary Notice
            </div>
            <p className="text-slate-300 font-sans leading-relaxed">
              {systemInfo?.safety_disclaimer ||
                'RailOpt AI is a planning and decision-support prototype. It does not directly control railway signals, interlocking, or physical infrastructure. All maintenance block recommendations require authorized human review and approval.'}
            </p>
            <div className="pt-2 text-[11px] text-slate-500 font-mono border-t border-amber-900/40">
              Regulatory Compliance Standard: RDSO Decision Support Guideline Baseline · Phase 1
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
