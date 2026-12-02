import React, { useState, useEffect } from 'react';
import {
  Cpu,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  BarChart2,
  MessageSquareText,
  BookmarkCheck,
} from 'lucide-react';
import Card from '../common/Card';
import Badge from '../common/Badge';
import Button from '../common/Button';

export default function OptimizationResultsPanel({
  runDetail,
  canReview = false,
  onReviewCandidate,
  isBusy = false,
}) {
  const [focusedCandUid, setFocusedCandUid] = useState(null);
  const [reviewNotes, setReviewNotes] = useState('');
  const [reviewFeedback, setReviewFeedback] = useState(null);
  const [reviewError, setReviewError] = useState(null);

  useEffect(() => {
    if (runDetail?.candidates?.length > 0) {
      const sel = runDetail.candidates.find((c) => c.is_selected) || runDetail.candidates[0];
      setFocusedCandUid(sel.candidate_uid);
    } else {
      setFocusedCandUid(null);
    }
    setReviewFeedback(null);
    setReviewError(null);
  }, [runDetail]);

  if (!runDetail) {
    return (
      <Card
        title="Candidate Time-Slot Comparison Matrix"
        subtitle="Execute an optimization run or select a historical run below to inspect candidates and explanations"
        icon={Cpu}
      >
        <div className="text-xs font-mono text-slate-400 py-8 text-center">
          No optimization run selected. Configure parameters above and click Run Constraint Optimization.
        </div>
      </Card>
    );
  }

  const candidates = runDetail.candidates || [];
  const focusedCand = candidates.find((c) => c.candidate_uid === focusedCandUid) || candidates[0];
  const comp = runDetail.comparison_json || {};

  const statusBadgeVariant =
    runDetail.solver_status === 'OPTIMAL'
      ? 'emerald'
      : runDetail.solver_status === 'FEASIBLE'
      ? 'sky'
      : runDetail.solver_status === 'INFEASIBLE' || runDetail.solver_status === 'INVALID_INPUT'
      ? 'rose'
      : 'amber';

  const handleSelectForReview = async (candUid) => {
    setReviewFeedback(null);
    setReviewError(null);
    try {
      await onReviewCandidate(runDetail.run_uid, {
        selected_candidate_uid: candUid,
        review_status: 'SELECTED_FOR_REVIEW',
        review_notes: reviewNotes.trim() || `Selected ${candUid} for controller review (non-operational preview)`,
      });
      setReviewFeedback(`Recorded review selection for ${candUid}. Active operational timetable was NOT altered.`);
    } catch (err) {
      setReviewError(err.message);
    }
  };

  const breakdownWeighted = focusedCand?.objective_breakdown_json?.weighted || {};
  const maxCompVal = Math.max(0.01, ...Object.values(breakdownWeighted).map((v) => Number(v) || 0));

  return (
    <div className="space-y-6">
      {/* Execution & Baseline Comparison Summary */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 font-mono">
        <Card className="text-center">
          <div className="text-xs text-slate-400">Solver & Status</div>
          <div className="mt-1.5 flex items-center justify-center gap-2">
            <Badge variant={statusBadgeVariant} size="sm">{runDetail.solver_status}</Badge>
          </div>
          <div className="text-[11px] text-slate-400 mt-1.5">
            {runDetail.solver_name} v{runDetail.solver_version} · {runDetail.execution_time_ms} ms
          </div>
        </Card>

        <Card className="text-center">
          <div className="text-xs text-slate-400">Model Size</div>
          <div className="text-lg font-bold text-white mt-1">
            {runDetail.num_decision_variables} Vars / {runDetail.num_constraints} Constraints
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            Run {runDetail.run_uid}
          </div>
        </Card>

        <Card className="text-center">
          <div className="text-xs text-slate-400">Baseline vs Optimized Obj</div>
          <div className="text-lg font-bold text-amber-400 mt-1">
            {comp.baseline_feasible ? `${comp.baseline_objective_score?.toFixed(3)}` : 'INFEASIBLE'} →{' '}
            <span className="text-emerald-400">
              {comp.optimized_objective_score != null ? comp.optimized_objective_score.toFixed(3) : 'NONE'}
            </span>
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            Lower total cost is preferred
          </div>
        </Card>

        <Card className="text-center">
          <div className="text-xs text-slate-400">Heuristic Delay Delta</div>
          <div className="text-lg font-bold text-sky-300 mt-1">
            {comp.baseline_delay_minutes ?? '-'}m → {comp.optimized_delay_minutes ?? '-'}m
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            Review: {runDetail.review_status}
          </div>
        </Card>
      </div>

      {/* Candidate Comparison Matrix */}
      <Card
        title="Candidate Time-Slot Comparison Matrix"
        subtitle={comp.summary || 'Evaluated baseline, selected, alternative, and rejected candidates'}
        icon={Cpu}
        action={<Badge variant="amber" size="xs">{candidates.length} CANDIDATES PERSISTED</Badge>}
      >
        {reviewError && (
          <div className="mb-3 p-3 rounded border border-rose-800 bg-rose-950/30 text-rose-300 text-xs font-mono">
            {reviewError}
          </div>
        )}
        {reviewFeedback && (
          <div className="mb-3 p-3 rounded border border-emerald-800 bg-emerald-950/30 text-emerald-300 text-xs font-mono">
            {reviewFeedback}
          </div>
        )}

        <div className="overflow-x-auto border border-railway-border rounded">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="bg-railway-darkest border-b border-railway-border text-slate-400 uppercase text-[10px]">
                <th className="py-2.5 px-3">Rank / Role</th>
                <th className="py-2.5 px-3">Candidate / Task</th>
                <th className="py-2.5 px-3">Section & Window</th>
                <th className="py-2.5 px-3">Feasibility</th>
                <th className="py-2.5 px-3">Affected Trains</th>
                <th className="py-2.5 px-3">Est. Delay</th>
                <th className="py-2.5 px-3">Objective Score</th>
                <th className="py-2.5 px-3 text-right">Review Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/40">
              {candidates.map((cand) => {
                const isFocused = cand.candidate_uid === focusedCand?.candidate_uid;
                return (
                  <tr
                    key={cand.candidate_uid}
                    onClick={() => setFocusedCandUid(cand.candidate_uid)}
                    className={`cursor-pointer transition-colors ${
                      isFocused
                        ? 'bg-amber-950/20'
                        : !cand.is_feasible
                        ? 'bg-rose-950/10 hover:bg-rose-950/20'
                        : 'hover:bg-railway-card/40'
                    }`}
                  >
                    <td className="py-2.5 px-3 whitespace-nowrap">
                      <div className="flex flex-wrap items-center gap-1">
                        <span className="font-bold text-amber-400">
                          {cand.is_feasible ? `#${cand.rank_order}` : 'REJ'}
                        </span>
                        {cand.is_selected && <Badge variant="emerald" size="xs">SELECTED</Badge>}
                        {cand.is_baseline && <Badge variant="sky" size="xs">BASELINE</Badge>}
                      </div>
                    </td>
                    <td className="py-2.5 px-3">
                      <div className="font-semibold text-white">{cand.candidate_uid}</div>
                      <div className="text-[10px] text-slate-400">{cand.task_title}</div>
                    </td>
                    <td className="py-2.5 px-3 text-slate-200 whitespace-nowrap">
                      <div>{cand.start_time} – {cand.end_time} ({cand.duration_minutes}m)</div>
                      <div className="text-[10px] text-slate-400">{cand.track_section_id}</div>
                    </td>
                    <td className="py-2.5 px-3">
                      <Badge variant={cand.is_feasible ? 'emerald' : 'rose'} size="xs">
                        {cand.is_feasible ? 'FEASIBLE' : 'INFEASIBLE'}
                      </Badge>
                    </td>
                    <td className="py-2.5 px-3 text-slate-200">
                      {cand.affected_trains_count} ({cand.affected_high_priority_count} High)
                    </td>
                    <td className="py-2.5 px-3 font-semibold text-rose-300">
                      +{cand.estimated_delay_minutes}m
                    </td>
                    <td className="py-2.5 px-3 font-bold text-amber-300">
                      {cand.objective_score.toFixed(3)}
                    </td>
                    <td className="py-2.5 px-3 text-right" onClick={(e) => e.stopPropagation()}>
                      <Button
                        variant={runDetail.selected_candidate_uid === cand.candidate_uid && runDetail.review_status === 'SELECTED_FOR_REVIEW' ? 'primary' : 'outline'}
                        size="sm"
                        disabled={!canReview || !cand.is_feasible || isBusy}
                        icon={BookmarkCheck}
                        onClick={() => handleSelectForReview(cand.candidate_uid)}
                      >
                        {runDetail.selected_candidate_uid === cand.candidate_uid && runDetail.review_status === 'SELECTED_FOR_REVIEW'
                          ? 'Reviewed'
                          : 'Select for Review'}
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {canReview && (
          <div className="mt-3 flex flex-col sm:flex-row items-center gap-2 font-mono text-xs">
            <input
              type="text"
              value={reviewNotes}
              onChange={(e) => setReviewNotes(e.target.value)}
              placeholder="Optional controller review notes (selecting a candidate does NOT alter live schedules)..."
              className="w-full bg-railway-darkest border border-railway-border rounded px-3 py-1.5 text-slate-200"
            />
          </div>
        )}
      </Card>

      {/* Focused Candidate Breakdown, Constraints & Explainability */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card
          title={`Objective Breakdown (${focusedCand?.candidate_uid || '-'})`}
          subtitle="Weighted normalized cost contribution per objective term (lower is better)"
          icon={BarChart2}
        >
          <div className="space-y-3 font-mono text-xs">
            {Object.entries(breakdownWeighted).map(([key, val]) => {
              const num = Number(val) || 0;
              const pct = Math.min(100, (num / maxCompVal) * 100);
              return (
                <div key={key} className="space-y-1">
                  <div className="flex justify-between text-[11px]">
                    <span className="text-slate-300">{key.replace(/_/g, ' ').toUpperCase()}</span>
                    <span className="text-amber-300 font-semibold">{num.toFixed(4)}</span>
                  </div>
                  <div className="w-full h-2 bg-railway-darkest rounded overflow-hidden border border-railway-border/60">
                    <div className="h-full bg-amber-500" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}

            {focusedCand && (
              <div className="mt-3 p-3 rounded bg-railway-darkest border border-railway-border text-[11px] space-y-1">
                <div className="text-slate-300">
                  <strong>Rationale:</strong>{' '}
                  {focusedCand.selection_rationale || focusedCand.rejection_reason || 'Evaluated candidate.'}
                </div>
                {focusedCand.hard_constraint_violations_json?.length > 0 && (
                  <div className="text-rose-300">
                    <strong>Violations:</strong> {focusedCand.hard_constraint_violations_json.join(' | ')}
                  </div>
                )}
              </div>
            )}
          </div>
        </Card>

        <Card
          title="Constraint Checks & Solver Explainability"
          subtitle="Hard constraint guarantees, soft constraint penalties, and diagnostic notices"
          icon={MessageSquareText}
        >
          <div className="space-y-3 font-mono text-xs">
            <div className="space-y-1.5">
              {(runDetail.hard_constraints_json || []).map((hc) => (
                <div
                  key={hc.constraint_id}
                  className="p-2 rounded bg-railway-darkest border border-railway-border flex items-start justify-between gap-2"
                >
                  <div>
                    <div className="text-slate-200 font-semibold">{hc.constraint_id}: {hc.name}</div>
                    <div className="text-[11px] text-slate-400 font-sans">
                      {hc.violation_details || hc.description}
                    </div>
                  </div>
                  <Badge variant={hc.satisfied ? 'emerald' : 'rose'} size="xs">
                    {hc.satisfied ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />}
                    {hc.satisfied ? 'SATISFIED' : 'VIOLATED'}
                  </Badge>
                </div>
              ))}
            </div>

            <div className="p-3 rounded bg-railway-darkest border border-railway-border space-y-1">
              <div className="text-[11px] text-amber-300 font-semibold uppercase">
                Solver Diagnostics & Trade-offs
              </div>
              {(runDetail.explanations_json || []).map((line, i) => (
                <div key={i} className="text-[11px] text-slate-300 font-sans">• {line}</div>
              ))}
            </div>

            {runDetail.warnings_json?.length > 0 && (
              <div className="p-2.5 rounded bg-amber-950/20 border border-amber-800/60 text-amber-200 text-[11px] flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                <div>{runDetail.warnings_json.join(' | ')}</div>
              </div>
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
