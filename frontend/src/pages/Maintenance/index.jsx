import React from 'react';
import {
  Wrench,
  AlertTriangle,
  Calendar,
  Layers,
  Clock,
  ShieldCheck,
  CheckCircle,
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import StatusDot from '../../components/common/StatusDot';

export default function Maintenance() {
  const DEFECTS = [
    {
      id: 'DEF-8901',
      location: 'KM 14.2 – SEC-NDLS-GZB-DN',
      defectType: 'Rail Surface Fatigue / Micro-fissure',
      severity: 'CRITICAL',
      detectedDate: '2026-11-28',
      recommendedAction: 'Rail section grinding & ultrasonic scan',
      requiredDuration: '3 hours',
      status: 'PENDING_BLOCK',
    },
    {
      id: 'DEF-8902',
      location: 'KM 22.8 – SEC-GZB-CNB-UP',
      defectType: 'Ballast Degradation / Track Settlement',
      severity: 'MODERATE',
      detectedDate: '2026-11-27',
      recommendedAction: 'Deep tamping & packing by mechanical tamper',
      requiredDuration: '2.5 hours',
      status: 'SCHEDULED',
    },
    {
      id: 'DEF-8903',
      location: 'KM 04.1 – GZB Yard Loop 1',
      defectType: 'Points & Crossing Tongue Rail Wear',
      severity: 'LOW',
      detectedDate: '2026-11-26',
      recommendedAction: 'Switch blade weld repair & lubrication',
      requiredDuration: '1.5 hours',
      status: 'IN_PLANNING',
    },
  ];

  const SCHEDULE = [
    {
      date: 'Tonight (22:30 UTC)',
      block: 'SEC-NDLS-GZB-DN (Down Main)',
      crew: 'Engineering Gang 04 (Northern Division)',
      equipment: 'Track Tamping Machine B-12',
      duration: '3h 30m',
      status: 'CONFIRMED',
    },
    {
      date: 'Tomorrow (01:15 UTC)',
      block: 'SEC-GZB-CNB-UP (Up Main)',
      crew: 'Overhead Electrical (OHE) Unit 2',
      equipment: 'Tower Wagon TW-08',
      duration: '2h 30m',
      status: 'PENDING_SLOT',
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Maintenance & Defect Management"
        description="Track geometry inspection defects, scheduled repair tasks, engineering plant assignments, and block duration requisitions."
        badgeText="ENGINEERING CREW"
        badgeVariant="orange"
      />

      {/* Track Defect Inventory Table */}
      <Card
        title="Track Defect Inventory & Inspection Log"
        subtitle="Ultrasonic testing & track recording car defect alerts"
        icon={AlertTriangle}
        action={<Badge variant="rose">1 CRITICAL DEFECT</Badge>}
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-railway-border/80 text-slate-400 uppercase text-[10px] tracking-wider">
                <th className="py-2.5 px-3">Defect ID</th>
                <th className="py-2.5 px-3">Track Location</th>
                <th className="py-2.5 px-3">Defect Description</th>
                <th className="py-2.5 px-3">Severity</th>
                <th className="py-2.5 px-3">Required Window</th>
                <th className="py-2.5 px-3">Block Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/40 text-slate-200">
              {DEFECTS.map((defect) => {
                const isCrit = defect.severity === 'CRITICAL';
                return (
                  <tr key={defect.id} className="hover:bg-railway-card/40 transition-colors">
                    <td className="py-3 px-3 font-semibold text-amber-400">{defect.id}</td>
                    <td className="py-3 px-3">{defect.location}</td>
                    <td className="py-3 px-3 font-sans text-slate-300">
                      <div>{defect.defectType}</div>
                      <div className="text-[11px] text-slate-400 font-mono mt-0.5">
                        Action: {defect.recommendedAction}
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <Badge
                        variant={
                          isCrit ? 'rose' : defect.severity === 'MODERATE' ? 'amber' : 'slate'
                        }
                        size="xs"
                      >
                        {defect.severity}
                      </Badge>
                    </td>
                    <td className="py-3 px-3 text-slate-300">{defect.requiredDuration}</td>
                    <td className="py-3 px-3">
                      <Badge
                        variant={
                          defect.status === 'SCHEDULED'
                            ? 'emerald'
                            : defect.status === 'PENDING_BLOCK'
                            ? 'amber'
                            : 'slate'
                        }
                        size="xs"
                      >
                        <StatusDot
                          status={
                            defect.status === 'SCHEDULED'
                              ? 'emerald'
                              : defect.status === 'PENDING_BLOCK'
                              ? 'amber'
                              : 'slate'
                          }
                        />
                        {defect.status}
                      </Badge>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Repair Schedule & Workload Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card
          title="Scheduled Repair Block Execution"
          subtitle="Confirmed maintenance possessions and crew dispatches"
          icon={Calendar}
        >
          <div className="space-y-3 font-mono text-xs">
            {SCHEDULE.map((item, idx) => (
              <div
                key={idx}
                className="p-3.5 rounded bg-railway-card/60 border border-railway-border space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-amber-400">{item.block}</span>
                  <Badge variant={item.status === 'CONFIRMED' ? 'emerald' : 'amber'} size="xs">
                    {item.status}
                  </Badge>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px] text-slate-400">
                  <div>Date / Time: <span className="text-white">{item.date}</span></div>
                  <div>Planned Duration: <span className="text-white">{item.duration}</span></div>
                  <div>Assigned Crew: <span className="text-slate-200 font-sans">{item.crew}</span></div>
                  <div>Heavy Machinery: <span className="text-slate-200 font-sans">{item.equipment}</span></div>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card
          title="Maintenance Workload & Safety Rules"
          subtitle="Statutory maintenance intervals and engineer safety protocols"
          icon={ShieldCheck}
        >
          <div className="space-y-3 font-mono text-xs">
            <div className="p-3 rounded bg-railway-card border border-railway-border flex items-center justify-between">
              <div>
                <span className="text-slate-400 block text-[11px]">Monthly Block Target:</span>
                <span className="text-white font-semibold text-sm">45 Hours Corridor Allocation</span>
              </div>
              <Badge variant="emerald">82% ACHIEVED</Badge>
            </div>
            <div className="p-3 rounded bg-railway-card border border-railway-border flex items-center justify-between">
              <div>
                <span className="text-slate-400 block text-[11px]">Caution Speed Order Count:</span>
                <span className="text-amber-400 font-semibold text-sm">2 Speed Restrictions Active</span>
              </div>
              <Badge variant="amber">CAUTION ZONE</Badge>
            </div>
            <div className="p-3 rounded bg-railway-darkest border border-railway-border/60 text-[11px] text-slate-400 font-sans leading-relaxed">
              <strong>Mandatory Safety Boundary:</strong> All track possessions require physical and electrical isolation
              confirmation by field supervisors prior to permit issuance. RailOpt AI operates as planning advisory.
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
