import React from 'react';
import {
  Activity,
  Layers,
  AlertTriangle,
  Train,
  CheckCircle2,
  Clock,
  ArrowRight,
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import StatusDot from '../../components/common/StatusDot';
import { useScenario } from '../../context/ScenarioContext';
import { TRACK_SECTIONS } from '../../services/trackSectionService';
import { BLOCK_STATUSES } from '../../services/maintenanceBlockService';

export default function Operations() {
  const { activeScenario, maintenanceDrafts, evaluationResult } = useScenario();

  const trains = activeScenario?.trains || [];

  // Map track sections with live train occupancy and maintenance blocks
  const sectionsWithStatus = TRACK_SECTIONS.map((sec) => {
    const sectionTrains = trains.filter((t) => t.track_section === sec.id);
    const draftOnSection = maintenanceDrafts.find((d) => d.track_section_id === sec.id);

    let status = 'AVAILABLE';
    let occupancy = 'Clear';
    let speed = `${sec.speedLimitKmph} km/h`;

    if (draftOnSection) {
      status = 'BLOCKED_MAINTENANCE';
      occupancy = `${draftOnSection.maintenance_type} [${draftOnSection.start_time} - ${draftOnSection.end_time}]`;
      speed = '0 km/h (Work in progress)';
    } else if (sectionTrains.length > 0) {
      status = 'OCCUPIED_RUNNING';
      const train = sectionTrains[0];
      occupancy = `${sectionTrains.length} Train(s) (${train.category} #${train.train_number})`;
      speed = `${sec.speedLimitKmph} km/h`;
    }

    return {
      code: sec.id,
      name: sec.name,
      type: sec.direction === 'BOTH' ? 'LOOP LINE' : 'MAIN LINE',
      status,
      occupancy,
      speed,
      trainCount: sectionTrains.length
    };
  });

  const ALERTS = [
    {
      id: 'ALT-401',
      severity: 'amber',
      text: evaluationResult?.summary || 'Loop siding capacity standby for high-priority express overtaking.',
      time: 'Live status',
    },
    {
      id: 'ALT-402',
      severity: 'sky',
      text: `Scenario "${activeScenario?.name}" active with ${trains.length} scheduled services on Northern Corridor.`,
      time: 'Timetable feed',
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Operations & Track Management"
        description="Real-time track occupancy, loop-line clearance, speed restrictions, and train dispatch status."
        badgeText={`CORRIDOR: ${activeScenario?.name || 'NDLS - CNB'}`}
        badgeVariant="sky"
      />

      {/* Corridor Alert Panel */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {ALERTS.map((alert) => (
          <div
            key={alert.id}
            className="flex items-start gap-3 p-3.5 rounded border border-railway-border bg-railway-surface/90 text-xs font-mono"
          >
            <div className="p-1.5 rounded bg-railway-card text-amber-400 shrink-0">
              <AlertTriangle className="w-4 h-4" />
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="text-amber-400 font-semibold">{alert.id}</span>
                <span className="text-slate-500">&bull; {alert.time}</span>
              </div>
              <p className="text-slate-300 font-sans">{alert.text}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Track Section & Loop-line Matrix */}
      <Card
        title="Corridor Track Section Status Matrix"
        subtitle="Live state of track segments, speed caps, and rolling stock occupancy"
        icon={Activity}
        action={
          <Badge variant="emerald" size="xs">
            <StatusDot status="emerald" pulse /> ALL SENSORS CONNECTED
          </Badge>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-railway-border/80 text-slate-400 uppercase text-[10px] tracking-wider">
                <th className="py-2.5 px-3">Section Code</th>
                <th className="py-2.5 px-3">Section Name</th>
                <th className="py-2.5 px-3">Type</th>
                <th className="py-2.5 px-3">Operational Status</th>
                <th className="py-2.5 px-3">Current Occupancy</th>
                <th className="py-2.5 px-3 text-right">Speed Restriction</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/40 text-slate-200">
              {sectionsWithStatus.map((sec) => (
                <tr key={sec.code} className="hover:bg-railway-card/40 transition-colors">
                  <td className="py-2.5 px-3 text-amber-400 font-semibold">{sec.code}</td>
                  <td className="py-2.5 px-3 font-sans text-slate-100">{sec.name}</td>
                  <td className="py-2.5 px-3 text-slate-400">{sec.type}</td>
                  <td className="py-2.5 px-3">
                    <Badge
                      variant={
                        sec.status === 'AVAILABLE'
                          ? 'emerald'
                          : sec.status === 'BLOCKED_MAINTENANCE'
                          ? 'amber'
                          : 'sky'
                      }
                      size="xs"
                    >
                      {sec.status}
                    </Badge>
                  </td>
                  <td className="py-2.5 px-3 text-slate-300">{sec.occupancy}</td>
                  <td className="py-2.5 px-3 text-right font-semibold text-emerald-400">
                    {sec.speed}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Corridor Train Services Summary */}
      <Card
        title={`Corridor Services (${trains.length} Trains in Active Timetable)`}
        subtitle="Services mapped against corridor sections"
        icon={Train}
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-railway-border/80 text-slate-400 uppercase text-[10px] tracking-wider">
                <th className="py-2 px-3">Train Number</th>
                <th className="py-2 px-3">Name</th>
                <th className="py-2 px-3">Category</th>
                <th className="py-2 px-3">Priority</th>
                <th className="py-2 px-3">Origin &rarr; Destination</th>
                <th className="py-2 px-3">Departure</th>
                <th className="py-2 px-3">Arrival</th>
                <th className="py-2 px-3">Track Section</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/40 text-slate-200">
              {trains.slice(0, 10).map((t) => (
                <tr key={t.id || t.train_number} className="hover:bg-railway-card/40">
                  <td className="py-2 px-3 text-amber-400 font-bold">{t.train_number}</td>
                  <td className="py-2 px-3 text-white font-sans">{t.train_name}</td>
                  <td className="py-2 px-3">{t.category}</td>
                  <td className="py-2 px-3">
                    <Badge variant={t.priority === 'High' ? 'danger' : 'warning'} size="xs">
                      {t.priority}
                    </Badge>
                  </td>
                  <td className="py-2 px-3 text-slate-300">{t.origin} &rarr; {t.destination} ({t.direction})</td>
                  <td className="py-2 px-3 text-emerald-400">{t.departure_time}</td>
                  <td className="py-2 px-3 text-cyan-400">{t.arrival_time}</td>
                  <td className="py-2 px-3 text-slate-400 text-[11px]">{t.track_section}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {trains.length > 10 && (
            <div className="p-2 text-center text-xs text-gray-500 font-mono">
              + {trains.length - 10} additional trains in active scenario
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
