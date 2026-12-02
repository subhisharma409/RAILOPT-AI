import React, { useState, useMemo } from 'react';
import {
  Users,
  Search,
  Clock,
  Train,
  AlertCircle,
  ArrowRight,
  MapPin,
  Calendar,
  ShieldCheck,
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import { useScenario } from '../../context/ScenarioContext';
import { isIntervalOverlapping } from '../../utils/timeUtils';

export default function Passengers() {
  const [filterTrain, setFilterTrain] = useState('');
  const { activeScenario, maintenanceDrafts } = useScenario();

  const trains = activeScenario?.trains || [];

  // Calculate passenger transit view with live maintenance block impacts
  const processedTrains = useMemo(() => {
    return trains.map((t) => {
      // Check if train overlaps with any active maintenance draft on same track section
      let impactedDraft = null;
      for (const draft of maintenanceDrafts) {
        if (draft.track_section_id === t.track_section) {
          if (isIntervalOverlapping(t.departure_time, t.arrival_time, draft.start_time, draft.end_time)) {
            impactedDraft = draft;
            break;
          }
        }
      }

      const delayMinutes = impactedDraft ? (t.priority === 'High' ? 15 : 25) : 0;
      const currentStatus = delayMinutes > 0 ? 'REGULATION DELAY' : 'ON TIME';
      const maintenanceImpact = impactedDraft
        ? `Regulated via Loop Siding due to "${impactedDraft.title}" on ${t.track_section}`
        : 'Clear corridor assigned · No block interference';

      return {
        number: t.train_number,
        name: t.train_name,
        category: t.category,
        priority: t.priority,
        origin: t.origin,
        destination: t.destination,
        scheduledDep: `${t.departure_time} UTC`,
        estimatedDep: delayMinutes > 0 ? `${t.departure_time} (+${delayMinutes}m)` : `${t.departure_time} (On Time)`,
        currentStatus,
        delayMinutes,
        maintenanceImpact,
        trackSection: t.track_section
      };
    });
  }, [trains, maintenanceDrafts]);

  const filtered = processedTrains.filter(
    (t) =>
      t.number.toLowerCase().includes(filterTrain.toLowerCase()) ||
      t.name.toLowerCase().includes(filterTrain.toLowerCase()) ||
      t.origin.toLowerCase().includes(filterTrain.toLowerCase()) ||
      t.destination.toLowerCase().includes(filterTrain.toLowerCase())
  );

  const activeAdvisoryDraft = maintenanceDrafts.length > 0 ? maintenanceDrafts[0] : null;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Passenger Information Dashboard"
        description="Public train schedule visibility, delay estimation caused by maintenance blocks, and traveler advisories."
        badgeText="PASSENGER TRANSIT"
        badgeVariant="sky"
      />

      {/* Passenger Notice Area */}
      <div className="p-4 rounded-lg bg-amber-950/20 border border-amber-900/60 flex items-start gap-3">
        <div className="p-2 rounded bg-amber-900/40 text-amber-400 shrink-0">
          <AlertCircle className="w-5 h-5" />
        </div>
        <div className="space-y-1">
          <h4 className="text-sm font-semibold text-amber-300 font-mono">
            OPERATIONAL ADVISORY &mdash; SCHEDULED TRACK MAINTENANCE POSSESSION
          </h4>
          <p className="text-xs text-slate-300 leading-relaxed font-sans">
            {activeAdvisoryDraft
              ? `Maintenance block "${activeAdvisoryDraft.title}" is planned on ${activeAdvisoryDraft.track_section_id} between ${activeAdvisoryDraft.start_time} and ${activeAdvisoryDraft.end_time} UTC. Scheduled trains on this sector are operating with planned loop-line regulation.`
              : 'All corridor tracks are currently clear for normal scheduled passenger operations.'}
          </p>
        </div>
      </div>

      {/* Train Search Filter */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 bg-railway-surface/60 p-3 rounded-lg border border-railway-border/80">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            value={filterTrain}
            onChange={(e) => setFilterTrain(e.target.value)}
            placeholder="Search by train number (e.g. 12001), name, or station..."
            className="w-full bg-railway-darkest border border-railway-border/80 rounded py-2 pl-9 pr-3 text-xs font-mono text-slate-200 placeholder-slate-500 focus:outline-none focus:border-amber-500"
          />
        </div>
        <div className="flex items-center gap-2 text-xs font-mono text-slate-400">
          <span>SHOWING: <strong className="text-slate-200">{filtered.length}</strong> / {processedTrains.length} SERVICES</span>
        </div>
      </div>

      {/* Train Schedule Information Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.length === 0 ? (
          <div className="col-span-3 text-center py-12 text-gray-500 font-mono text-xs">
            No passenger services match the query.
          </div>
        ) : (
          filtered.map((train) => (
            <Card key={train.number} className="relative overflow-hidden">
              <div className="flex items-start justify-between gap-2 mb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-amber-400 font-mono font-bold text-sm">
                      #{train.number}
                    </span>
                    <Badge variant={train.category === 'Express' ? 'amber' : 'sky'} size="xs">
                      {train.category}
                    </Badge>
                  </div>
                  <h3 className="text-white font-medium text-sm mt-0.5">{train.name}</h3>
                </div>
                <Badge
                  variant={train.currentStatus === 'ON TIME' ? 'emerald' : 'amber'}
                  size="xs"
                >
                  {train.currentStatus}
                </Badge>
              </div>

              <div className="space-y-2 text-xs font-mono border-t border-railway-border/60 pt-3">
                <div className="flex items-center justify-between text-slate-400">
                  <span>Route:</span>
                  <span className="text-slate-200 font-sans">
                    {train.origin} &rarr; {train.destination}
                  </span>
                </div>

                <div className="flex items-center justify-between text-slate-400">
                  <span>Scheduled Dep:</span>
                  <span className="text-slate-200">{train.scheduledDep}</span>
                </div>

                <div className="flex items-center justify-between text-slate-400">
                  <span>Estimated Dep:</span>
                  <span
                    className={
                      train.delayMinutes > 0
                        ? 'text-amber-400 font-semibold'
                        : 'text-emerald-400 font-semibold'
                    }
                  >
                    {train.estimatedDep}
                  </span>
                </div>

                <div className="p-2 rounded bg-railway-darkest/60 border border-railway-border/40 text-[11px] text-slate-400 font-sans">
                  <span className="text-slate-500 block font-mono text-[10px] uppercase">
                    Maintenance Impact:
                  </span>
                  {train.maintenanceImpact}
                </div>
              </div>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
