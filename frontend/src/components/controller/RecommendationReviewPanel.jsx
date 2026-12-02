import React from 'react';
import { AlertTriangle, CheckCircle2, AlertOctagon, Clock, ShieldAlert, Award, ArrowRight, Info } from 'lucide-react';
import Badge from '../common/Badge';
import Button from '../common/Button';
import { formatDuration } from '../../utils/timeUtils';
import { SAFETY_DISCLAIMER } from '../../services/schedulingPreviewService';

export default function RecommendationReviewPanel({
  evaluationResult,
  candidateWindows,
  onApplyCandidate
}) {
  if (!evaluationResult) {
    return (
      <div className="bg-[#111a2e] border border-[#20304f] rounded-lg p-6 shadow-md text-center text-gray-500 font-mono text-xs">
        <Info className="w-8 h-8 text-gray-600 mx-auto mb-2" />
        <span>Select or create a maintenance draft and click "Evaluate Feasibility" to view conflict simulation.</span>
      </div>
    );
  }

  const {
    status,
    feasibilityScore,
    totalDelayMinutes,
    impactedTrains = [],
    draftCollisions = [],
    summary,
    disclaimer
  } = evaluationResult;

  const candidates = candidateWindows?.candidates || [];

  return (
    <div className="bg-[#111a2e] border border-[#20304f] rounded-lg p-5 shadow-md space-y-5 font-mono text-xs">
      {/* Safety Mandatory Disclaimer Header */}
      <div className="bg-amber-950/40 border border-amber-800/80 rounded-md p-3 flex items-center justify-between text-amber-300">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
          <span className="font-bold tracking-wider text-[11px] uppercase">
            {disclaimer || SAFETY_DISCLAIMER}
          </span>
        </div>
        <span className="text-[10px] text-amber-400/80 hidden sm:inline">DECISION-SUPPORT MODE</span>
      </div>

      {/* Summary Feasibility Score Card */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 bg-[#0b1220] p-4 rounded-lg border border-[#20304f]">
        {/* Score */}
        <div className="flex items-center gap-3">
          <div className="text-3xl font-extrabold text-rail-amber">
            {feasibilityScore}%
          </div>
          <div>
            <div className="text-gray-400 text-[11px]">FEASIBILITY SCORE</div>
            <div className="font-semibold text-gray-200 mt-0.5">
              {feasibilityScore >= 80 ? 'HIGH FEASIBILITY' : (feasibilityScore >= 50 ? 'MODERATE IMPACT' : 'HIGH DISRUPTION')}
            </div>
          </div>
        </div>

        {/* Impacted Trains Count */}
        <div className="flex items-center gap-3 border-t md:border-t-0 md:border-l border-[#20304f] pt-2 md:pt-0 md:pl-4">
          <div className="text-3xl font-extrabold text-blue-400">
            {impactedTrains.length}
          </div>
          <div>
            <div className="text-gray-400 text-[11px]">INTERSECTING TRAINS</div>
            <div className="text-gray-300 mt-0.5">
              {impactedTrains.filter(t => t.priority === 'High').length} High-Priority Express
            </div>
          </div>
        </div>

        {/* Delay Penalty */}
        <div className="flex items-center gap-3 border-t md:border-t-0 md:border-l border-[#20304f] pt-2 md:pt-0 md:pl-4">
          <div className="text-3xl font-extrabold text-rose-400">
            +{totalDelayMinutes}m
          </div>
          <div>
            <div className="text-gray-400 text-[11px]">TOTAL DELAY PENALTY</div>
            <div className="text-gray-300 mt-0.5">Across corridor services</div>
          </div>
        </div>
      </div>

      {/* Evaluation Diagnostic Summary */}
      <div className="p-3 bg-[#16233f] border border-[#20304f] rounded text-gray-300 flex items-start gap-2.5">
        {feasibilityScore >= 80 ? (
          <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
        ) : (
          <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
        )}
        <div>
          <div className="font-semibold text-white">Scheduling Conflict Analysis</div>
          <div className="text-gray-400 mt-0.5 leading-relaxed">{summary}</div>
        </div>
      </div>

      {/* Draft Collisions (if any) */}
      {draftCollisions.length > 0 && (
        <div className="border border-rose-800/60 bg-rose-950/30 rounded p-3 text-rose-300 space-y-2">
          <div className="flex items-center gap-2 font-bold text-rose-400">
            <AlertOctagon className="w-4 h-4" />
            <span>MAINTENANCE POSSESSION OVERLAP DETECTED</span>
          </div>
          <p className="text-[11px] text-rose-200">
            The proposed block coincides with existing maintenance draft(s) on the same section:
          </p>
          <ul className="list-disc list-inside space-y-1 text-[11px]">
            {draftCollisions.map((col, idx) => (
              <li key={idx}>
                <strong>{col.title}</strong> [{col.block_code}] scheduled from {col.start_time} to {col.end_time}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Impacted Trains Detail Table */}
      {impactedTrains.length > 0 && (
        <div className="space-y-2">
          <div className="font-semibold text-gray-300 flex items-center justify-between">
            <span>CONCURRENT TRACK OCCUPANCIES ({impactedTrains.length} SERVICES)</span>
            <span className="text-[11px] text-gray-500">Requires Dispatcher Concurrence</span>
          </div>
          <div className="border border-[#20304f] rounded overflow-hidden">
            <table className="w-full text-left divide-y divide-[#20304f]">
              <thead className="bg-[#0b1220] text-gray-400 text-[10px] uppercase">
                <tr>
                  <th className="px-3 py-2">TRAIN</th>
                  <th className="px-3 py-2">CATEGORY</th>
                  <th className="px-3 py-2">TIMING</th>
                  <th className="px-3 py-2">EST. DELAY</th>
                  <th className="px-3 py-2">DISPATCH ACTION</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1a2640] bg-[#0d1527]">
                {impactedTrains.map((train) => (
                  <tr key={train.id || train.train_number} className="hover:bg-[#16233f]">
                    <td className="px-3 py-2 font-bold text-rail-amber">
                      {train.train_number} - {train.train_name}
                    </td>
                    <td className="px-3 py-2">
                      <Badge variant={train.priority === 'High' ? 'danger' : 'warning'}>
                        {train.category} ({train.priority})
                      </Badge>
                    </td>
                    <td className="px-3 py-2 text-gray-300">
                      {train.departure_time} &rarr; {train.arrival_time}
                    </td>
                    <td className="px-3 py-2 text-rose-400 font-semibold">
                      +{train.estimatedDelayMinutes}m
                    </td>
                    <td className="px-3 py-2 text-gray-400 text-[11px]">
                      {train.regulationAction}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Candidate Windows Comparison (Candidates A, B, C) */}
      {candidates.length > 0 && (
        <div className="space-y-3 pt-3 border-t border-[#20304f]">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-semibold text-gray-200">
              <Award className="w-4 h-4 text-rail-amber" />
              <span>CANDIDATE WINDOW COMPARISON (DETERMINISTIC SIMULATION)</span>
            </div>
            <span className="text-[11px] text-gray-500">3 Candidates Evaluated</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {candidates.map((cand) => {
              const isBest = cand.isBestChoice;
              return (
                <div
                  key={cand.id}
                  className={`p-3.5 rounded-lg border flex flex-col justify-between gap-3 ${
                    isBest
                      ? 'border-emerald-600/80 bg-emerald-950/20'
                      : 'border-[#20304f] bg-[#0b1220]'
                  }`}
                >
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-gray-200">{cand.name}</span>
                      {isBest && (
                        <span className="text-[10px] bg-emerald-950 border border-emerald-500 text-emerald-400 px-1.5 py-0.5 rounded font-bold">
                          BEST
                        </span>
                      )}
                    </div>

                    <div className="flex items-center gap-2 text-xs">
                      <Clock className="w-3.5 h-3.5 text-rail-amber" />
                      <span className="text-white font-semibold">{cand.startTime} &ndash; {cand.endTime}</span>
                      <span className="text-gray-400">({formatDuration(cand.durationMinutes)})</span>
                    </div>

                    <div>
                      <Badge
                        variant={
                          cand.badge === 'RECOMMENDED'
                            ? 'success'
                            : (cand.badge === 'HIGH CONFLICT' ? 'danger' : 'warning')
                        }
                      >
                        {cand.badge}
                      </Badge>
                    </div>

                    <p className="text-[11px] text-gray-400 leading-relaxed">
                      {cand.rationale}
                    </p>

                    <div className="text-[11px] text-gray-500 pt-1 border-t border-[#1a2640]">
                      Conflicts: <strong className="text-gray-300">{cand.evaluation.impactedTrains.length}</strong> | Delay: <strong className="text-rose-400">+{cand.evaluation.totalDelayMinutes}m</strong>
                    </div>
                  </div>

                  {onApplyCandidate && (
                    <Button
                      size="sm"
                      variant={isBest ? 'primary' : 'outline'}
                      onClick={() => onApplyCandidate(cand)}
                      className="w-full text-xs py-1.5 flex items-center justify-center gap-1.5"
                    >
                      <span>Apply Window</span>
                      <ArrowRight className="w-3 h-3" />
                    </Button>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
