import React from 'react';
import {
  Train,
  ShieldCheck,
  AlertTriangle,
  Clock,
  Activity,
  Layers,
  Sparkles,
  ArrowUpRight,
  TrendingUp,
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import StatusDot from '../../components/common/StatusDot';
import FutureNotice from '../../components/common/FutureNotice';
import { useScenario } from '../../context/ScenarioContext';
import { TRACK_SECTIONS } from '../../services/trackSectionService';

export default function Dashboard() {
  const { activeScenario, maintenanceDrafts, evaluationResult } = useScenario();

  const trains = activeScenario?.trains || [];
  const activeDraftsCount = maintenanceDrafts.length;
  const highConflictCount = evaluationResult?.impactedTrains?.filter(t => t.priority === 'High').length || 0;

  const METRICS = [
    {
      label: 'Active Monitored Trains',
      value: String(trains.length),
      change: `${activeScenario?.name || 'Northern Corridor'}`,
      icon: Train,
      variant: 'sky',
      badge: activeScenario?.isDefault ? 'BASELINE' : 'CUSTOM',
    },
    {
      label: 'Corridor Track Sections',
      value: String(TRACK_SECTIONS.length),
      change: 'NDLS - CNB Corridor Topology',
      icon: ShieldCheck,
      variant: 'emerald',
      badge: 'TOPOLOGY ACTIVE',
    },
    {
      label: 'Active Block Requests',
      value: String(activeDraftsCount),
      change: `${highConflictCount} high-priority conflict(s)`,
      icon: AlertTriangle,
      variant: 'amber',
      badge: 'DRAFTS LOADED',
    },
    {
      label: 'Feasibility Rating',
      value: evaluationResult ? `${evaluationResult.feasibilityScore}%` : '94%',
      change: evaluationResult?.summary || 'Standard timetable slot available',
      icon: Layers,
      variant: 'orange',
      badge: 'SIMULATED',
    },
  ];

  const RECENT_ACTIVITIES = [
    {
      id: 'ACT-101',
      time: '16:42:10 UTC',
      section: 'SEC-NDLS-GZB-UP',
      event: `Timetable scenario "${activeScenario?.name}" active with ${trains.length} scheduled services`,
      status: 'completed',
    },
    {
      id: 'ACT-102',
      time: '16:30:00 UTC',
      section: 'SEC-GZB-CNB-DN',
      event: `Maintenance block drafts evaluated (${activeDraftsCount} active draft specifications)`,
      status: 'completed',
    },
    {
      id: 'ACT-103',
      time: '16:15:22 UTC',
      section: 'SEC-NDLS-GZB-UP',
      event: 'Deterministic interval overlap and conflict preview engine running',
      status: 'completed',
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Operations Overview"
        description="Railway corridor operational state, maintenance window availability, and AI planning decision support."
        badgeText={`SCENARIO: ${activeScenario?.name || 'NORTHERN CORRIDOR'}`}
        badgeVariant="amber"
      />

      {/* Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {METRICS.map((metric, idx) => {
          const Icon = metric.icon;
          return (
            <Card key={idx} className="relative overflow-hidden">
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-xs font-mono text-slate-400 truncate">
                  {metric.label}
                </span>
                <Badge variant={metric.variant} size="xs">
                  {metric.badge}
                </Badge>
              </div>
              <div className="flex items-baseline justify-between">
                <div className="text-2xl font-bold font-mono text-white tracking-tight">
                  {metric.value}
                </div>
                <div className="p-2 rounded bg-railway-card border border-railway-border/80 text-amber-400">
                  <Icon className="w-5 h-5" />
                </div>
              </div>
              <div className="mt-2 text-[11px] font-mono text-slate-400 flex items-center gap-1 truncate">
                <TrendingUp className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                <span className="truncate">{metric.change}</span>
              </div>
            </Card>
          );
        })}
      </div>

      {/* Main Grid: Network Preview & Maintenance Schedule Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Network & Track Preview */}
        <Card
          title="Track Corridor Availability Preview"
          subtitle="Northern Section corridor segment telemetry"
          icon={Activity}
          className="lg:col-span-2"
          action={
            <Badge variant="emerald" size="xs">
              <StatusDot status="emerald" pulse /> ALL SECTORS LIVE
            </Badge>
          }
        >
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div className="p-3 rounded bg-railway-card border border-railway-border">
                <div className="text-xs text-slate-400 font-mono">Up Line Corridor</div>
                <div className="text-lg font-bold text-slate-100 font-mono mt-1">
                  CLEAR (Normal)
                </div>
                <div className="text-[11px] text-slate-400 mt-0.5">Speed: 130 km/h &bull; {trains.filter(t => t.direction === 'UP').length} trains assigned</div>
              </div>
              <div className="p-3 rounded bg-railway-card border border-amber-900/50 bg-amber-950/20">
                <div className="text-xs text-amber-400 font-mono">Down Line Corridor</div>
                <div className="text-lg font-bold text-amber-300 font-mono mt-1">
                  BLOCK PLANNED
                </div>
                <div className="text-[11px] text-slate-400 mt-0.5">Speed: 130 km/h &bull; {trains.filter(t => t.direction === 'DN').length} trains assigned</div>
              </div>
              <div className="p-3 rounded bg-railway-card border border-railway-border">
                <div className="text-xs text-slate-400 font-mono">Loop Line Capacity</div>
                <div className="text-lg font-bold text-slate-100 font-mono mt-1">
                  3 / 4 Available
                </div>
                <div className="text-[11px] text-slate-400 mt-0.5">Loop 2 reserved for overtaking</div>
              </div>
            </div>

            {/* Synthetic Railway Track Schematic Representation */}
            <div className="p-4 rounded bg-railway-darkest border border-railway-border/60 font-mono text-xs">
              <div className="text-slate-400 text-[11px] uppercase tracking-wider mb-2 flex items-center justify-between">
                <span>Corridor Schematic: NDLS (New Delhi) &hArr; GZB (Ghaziabad) &hArr; CNB (Kanpur)</span>
                <span className="text-amber-400">SIMULATED SCHEMATIC</span>
              </div>
              <div className="space-y-2 py-2">
                <div className="flex items-center gap-2">
                  <span className="w-16 text-slate-500 text-[11px]">UP-MAIN:</span>
                  <div className="flex-1 h-3 rounded bg-slate-800 flex items-center px-1 overflow-hidden relative">
                    <div className="w-full h-1 bg-emerald-500/80 rounded" />
                    <div className="absolute left-[35%] w-2 h-2 rounded-full bg-amber-400 ring-2 ring-slate-900" title="Train in motion" />
                    <div className="absolute left-[70%] w-2 h-2 rounded-full bg-amber-400 ring-2 ring-slate-900" title="Train in motion" />
                  </div>
                  <span className="text-[11px] text-emerald-400 font-semibold">100% OK</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="w-16 text-slate-500 text-[11px]">DN-MAIN:</span>
                  <div className="flex-1 h-3 rounded bg-slate-800 flex items-center px-1 overflow-hidden relative">
                    <div className="w-[45%] h-1 bg-emerald-500/80 rounded" />
                    <div className="w-[30%] h-1 bg-amber-500 rounded animate-pulse" title="Planned Block Window" />
                    <div className="w-[25%] h-1 bg-emerald-500/80 rounded" />
                  </div>
                  <span className="text-[11px] text-amber-400 font-semibold">BLOCK PREP</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="w-16 text-slate-500 text-[11px]">LOOP-02:</span>
                  <div className="flex-1 h-3 rounded bg-slate-800 flex items-center px-1 overflow-hidden relative">
                    <div className="w-full h-1 bg-sky-500/80 rounded" />
                  </div>
                  <span className="text-[11px] text-sky-400 font-semibold">STANDBY</span>
                </div>
              </div>
            </div>
          </div>
        </Card>

        {/* AI Optimization Summary Card */}
        <Card
          title="Optimization Decision Engine"
          subtitle="Mathematical block solver state"
          icon={Sparkles}
          action={<Badge variant="amber">SIMULATION ACTIVE</Badge>}
        >
          <div className="space-y-4">
            <FutureNotice
              phase="Phase 2 Prototype"
              feature="Deterministic Track Conflict Simulation"
              description="Interval-based conflict detection active across timetable scenarios. Full MIP solver connects in Phase 3."
            />
            <div className="p-3 rounded bg-railway-card border border-railway-border space-y-2 text-xs font-mono">
              <div className="flex justify-between text-slate-400">
                <span>Active Timetable:</span>
                <span className="text-slate-200 truncate max-w-[150px]">{activeScenario?.name}</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Total Trains:</span>
                <span className="text-slate-200">{trains.length} services</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Evaluated Delay:</span>
                <span className="text-rose-400 font-bold">+{evaluationResult?.totalDelayMinutes || 0}m</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Feasibility Score:</span>
                <span className="text-amber-400 font-bold">{evaluationResult?.feasibilityScore || 94}%</span>
              </div>
            </div>
          </div>
        </Card>
      </div>

      {/* Recent Operational Activity Table */}
      <Card
        title="Recent Operational Activity Log"
        subtitle="System events, safety notices, and timetable ingest records"
        icon={Clock}
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-railway-border/80 text-slate-400 uppercase text-[10px] tracking-wider">
                <th className="py-2.5 px-3">Event ID</th>
                <th className="py-2.5 px-3">Timestamp (UTC)</th>
                <th className="py-2.5 px-3">Corridor Section</th>
                <th className="py-2.5 px-3">Description</th>
                <th className="py-2.5 px-3 text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/40 text-slate-200">
              {RECENT_ACTIVITIES.map((act) => (
                <tr key={act.id} className="hover:bg-railway-card/40 transition-colors">
                  <td className="py-2.5 px-3 text-amber-400 font-semibold">{act.id}</td>
                  <td className="py-2.5 px-3 text-slate-400">{act.time}</td>
                  <td className="py-2.5 px-3">{act.section}</td>
                  <td className="py-2.5 px-3 font-sans text-slate-300">{act.event}</td>
                  <td className="py-2.5 px-3 text-right">
                    <Badge
                      variant={act.status === 'completed' ? 'emerald' : 'amber'}
                      size="xs"
                    >
                      {act.status}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
