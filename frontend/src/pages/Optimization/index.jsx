import React from 'react';
import {
  Cpu,
  Sparkles,
  BarChart2,
  TrendingDown,
  CheckCircle,
  Clock,
  Layers,
  ArrowRight,
  ShieldAlert,
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import FutureNotice from '../../components/common/FutureNotice';
import { useScenario } from '../../context/ScenarioContext';
import { formatDuration } from '../../utils/timeUtils';
import { SAFETY_DISCLAIMER } from '../../services/schedulingPreviewService';

export default function Optimization() {
  const { activeScenario, candidateWindows, evaluationResult, activeDraft } = useScenario();

  const trains = activeScenario?.trains || [];
  const candidates = candidateWindows?.candidates || [
    {
      id: 'SLOT-OPT-01',
      name: 'Candidate A (Requested Slot)',
      startTime: '22:30',
      endTime: '02:00',
      durationMinutes: 210,
      badge: 'RECOMMENDED',
      rationale: 'Optimal low-density nocturnal window; minimal express regulation.',
      evaluation: {
        totalDelayMinutes: 18,
        impactedTrains: [1, 2],
        feasibilityScore: 94
      }
    },
    {
      id: 'SLOT-OPT-02',
      name: 'Candidate B (Optimal Night Window)',
      startTime: '01:15',
      endTime: '04:45',
      durationMinutes: 210,
      badge: 'FEASIBLE WITH REGULATION',
      rationale: 'Overlaps nocturnal freight; loop line regulation required.',
      evaluation: {
        totalDelayMinutes: 42,
        impactedTrains: [1, 2, 3, 4, 5],
        feasibilityScore: 81
      }
    },
    {
      id: 'SLOT-OPT-03',
      name: 'Candidate C (Midday Post-Peak)',
      startTime: '12:30',
      endTime: '16:00',
      durationMinutes: 210,
      badge: 'HIGH CONFLICT',
      rationale: 'Intersects scheduled passenger and express trains.',
      evaluation: {
        totalDelayMinutes: 145,
        impactedTrains: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14],
        feasibilityScore: 32
      }
    }
  ];

  const bestCandidate = candidates[0];

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Optimization & Analytics Solver"
        description="Mathematical optimization decision engine evaluating multi-criteria timetable constraints and candidate maintenance block windows."
        badgeText={`TIMETABLE: ${activeScenario?.name || 'NORTHERN CORRIDOR'}`}
        badgeVariant="amber"
      />

      <FutureNotice
        phase="Phase 2 Prototype"
        feature="Deterministic Track Conflict Simulation"
        description="Candidate window evaluations and timetable constraint penalties are computed locally. Full OR-Tools / MIP solver connects in Phase 3."
      />

      {/* Safety Notice */}
      <div className="bg-amber-950/40 border border-amber-800/80 rounded-md p-3 flex items-center justify-between text-amber-300 font-mono text-xs">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
          <span className="font-bold tracking-wider uppercase">
            {SAFETY_DISCLAIMER}
          </span>
        </div>
        <span className="text-[10px] text-amber-400/80 hidden sm:inline">DECISION SUPPORT ONLY</span>
      </div>

      {/* Solver Summary Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="text-center">
          <div className="text-xs text-slate-400 font-mono">Active Target Block</div>
          <div className="text-lg font-bold font-mono text-amber-400 mt-1 truncate">
            {activeDraft?.title || 'BLK-001'}
          </div>
          <div className="text-[11px] text-slate-500 font-mono mt-1">
            {activeDraft?.track_section_id || 'Corridor Main'}
          </div>
        </Card>
        <Card className="text-center">
          <div className="text-xs text-slate-400 font-mono">Timetable Services Scanned</div>
          <div className="text-xl font-bold font-mono text-white mt-1">
            {trains.length} Trains
          </div>
          <div className="text-[11px] text-slate-500 font-mono mt-1">Active Scenario</div>
        </Card>
        <Card className="text-center">
          <div className="text-xs text-slate-400 font-mono">Min Evaluated Delay</div>
          <div className="text-xl font-bold font-mono text-emerald-400 mt-1">
            +{bestCandidate?.evaluation?.totalDelayMinutes || 0}m
          </div>
          <div className="text-[11px] text-slate-500 font-mono mt-1">
            {bestCandidate?.name?.split(' ')[0] || 'Candidate A'}
          </div>
        </Card>
        <Card className="text-center">
          <div className="text-xs text-slate-400 font-mono">Feasibility Score</div>
          <div className="text-xl font-bold font-mono text-sky-400 mt-1">
            {bestCandidate?.evaluation?.feasibilityScore || 94}%
          </div>
          <div className="text-[11px] text-slate-500 font-mono mt-1">Feasibility Rank #1</div>
        </Card>
      </div>

      {/* Candidate Slot Comparison Matrix */}
      <Card
        title="Candidate Time-Slot Comparison Matrix"
        subtitle="Ranked maintenance opportunity windows evaluated against timetable disruption penalties"
        icon={Cpu}
        action={<Badge variant="amber">3 CANDIDATES EVALUATED</Badge>}
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-railway-border/80 text-slate-400 uppercase text-[10px] tracking-wider">
                <th className="py-2.5 px-3">Rank</th>
                <th className="py-2.5 px-3">Candidate Identifier</th>
                <th className="py-2.5 px-3">Candidate Window</th>
                <th className="py-2.5 px-3">Duration</th>
                <th className="py-2.5 px-3">Disruption Delay</th>
                <th className="py-2.5 px-3">Impacted Services</th>
                <th className="py-2.5 px-3">Feasibility Score</th>
                <th className="py-2.5 px-3 text-right">Evaluation Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/40 text-slate-200">
              {candidates.map((cand, idx) => (
                <tr key={cand.id} className="hover:bg-railway-card/40 transition-colors">
                  <td className="py-2.5 px-3 font-bold text-amber-400">#{idx + 1}</td>
                  <td className="py-2.5 px-3 font-semibold text-white">{cand.name}</td>
                  <td className="py-2.5 px-3 text-slate-300">
                    {cand.startTime} &ndash; {cand.endTime} UTC
                  </td>
                  <td className="py-2.5 px-3 text-slate-400">
                    {formatDuration(cand.durationMinutes)}
                  </td>
                  <td className="py-2.5 px-3 font-semibold text-rose-400">
                    +{cand.evaluation.totalDelayMinutes}m
                  </td>
                  <td className="py-2.5 px-3 text-slate-300">
                    {cand.evaluation.impactedTrains.length} services
                  </td>
                  <td className="py-2.5 px-3 text-emerald-400 font-bold">
                    {cand.evaluation.feasibilityScore}%
                  </td>
                  <td className="py-2.5 px-3 text-right">
                    <Badge
                      variant={
                        cand.badge === 'RECOMMENDED'
                          ? 'emerald'
                          : cand.badge === 'HIGH CONFLICT'
                          ? 'danger'
                          : 'amber'
                      }
                      size="xs"
                    >
                      {cand.badge}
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
