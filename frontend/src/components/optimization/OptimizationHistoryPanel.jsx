import React from 'react';
import { History } from 'lucide-react';
import Card from '../common/Card';
import Badge from '../common/Badge';

export default function OptimizationHistoryPanel({
  runs = [],
  activeRunUid = null,
  onSelectRun,
}) {
  return (
    <Card
      title={`Persisted Optimization Runs (${runs.length})`}
      subtitle="PostgreSQL traceable history linked to input scenarios and dataset provenance"
      icon={History}
    >
      {runs.length === 0 ? (
        <div className="text-xs font-mono text-slate-400 py-6 text-center">
          No historical optimization runs recorded in PostgreSQL yet.
        </div>
      ) : (
        <div className="overflow-x-auto border border-railway-border rounded">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="bg-railway-darkest border-b border-railway-border text-slate-400 uppercase text-[10px]">
                <th className="py-2 px-3">Run UID</th>
                <th className="py-2 px-3">Scenario</th>
                <th className="py-2 px-3">Solver</th>
                <th className="py-2 px-3">Status</th>
                <th className="py-2 px-3">Objective</th>
                <th className="py-2 px-3">Review</th>
                <th className="py-2 px-3">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/40">
              {runs.map((r) => (
                <tr
                  key={r.run_uid}
                  onClick={() => onSelectRun(r.run_uid)}
                  className={`cursor-pointer transition-colors ${
                    r.run_uid === activeRunUid ? 'bg-amber-950/20' : 'hover:bg-railway-card/40'
                  }`}
                >
                  <td className="py-2 px-3 font-semibold text-amber-300">{r.run_uid}</td>
                  <td className="py-2 px-3 text-slate-200">{r.scenario_name}</td>
                  <td className="py-2 px-3 text-slate-300">{r.solver_name}</td>
                  <td className="py-2 px-3">
                    <Badge
                      variant={
                        r.solver_status === 'OPTIMAL'
                          ? 'emerald'
                          : r.solver_status === 'FEASIBLE'
                          ? 'sky'
                          : 'rose'
                      }
                      size="xs"
                    >
                      {r.solver_status}
                    </Badge>
                  </td>
                  <td className="py-2 px-3 text-white font-bold">
                    {r.objective_value != null ? r.objective_value.toFixed(3) : '-'}
                  </td>
                  <td className="py-2 px-3">
                    <Badge variant={r.review_status === 'SELECTED_FOR_REVIEW' ? 'emerald' : 'slate'} size="xs">
                      {r.review_status}
                    </Badge>
                  </td>
                  <td className="py-2 px-3 text-slate-400">{r.execution_time_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
