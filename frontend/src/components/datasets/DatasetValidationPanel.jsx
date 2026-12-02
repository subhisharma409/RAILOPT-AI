import React, { useState } from 'react';
import { ShieldCheck, AlertTriangle, AlertOctagon, Info, BarChart3 } from 'lucide-react';
import Card from '../common/Card';
import Badge from '../common/Badge';

function ScoreBar({ label, score }) {
  const safe = Math.max(0, Math.min(100, Number(score) || 0));
  const barColor =
    safe >= 85 ? 'bg-emerald-500' : safe >= 60 ? 'bg-amber-500' : 'bg-rose-500';
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-[11px] font-mono">
        <span className="text-slate-300">{label}</span>
        <span className="text-white font-semibold">{safe.toFixed(1)}%</span>
      </div>
      <div className="w-full h-2 bg-railway-darkest rounded-full overflow-hidden border border-railway-border/60">
        <div className={`h-full ${barColor} transition-all duration-300`} style={{ width: `${safe}%` }} />
      </div>
    </div>
  );
}

export default function DatasetValidationPanel({ report }) {
  const [severityFilter, setSeverityFilter] = useState('ALL');

  if (!report) {
    return (
      <Card title="Validation Results & Data Quality Score" icon={BarChart3}>
        <div className="text-xs font-mono text-slate-400 py-6 text-center">
          Select a dataset to view deterministic validation findings and quality metrics.
        </div>
      </Card>
    );
  }

  const q = report.quality_metrics;
  const issues = (report.issues || []).filter(
    (iss) => severityFilter === 'ALL' || iss.severity === severityFilter
  );

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card
          title="Overall Data Quality Score"
          subtitle="Deterministic 5-dimension evaluation"
          icon={BarChart3}
          action={
            <Badge
              variant={
                q.overall_score >= 85 ? 'emerald' : q.overall_score >= 60 ? 'amber' : 'rose'
              }
              size="xs"
            >
              {report.validation_status}
            </Badge>
          }
        >
          <div className="flex flex-col items-center justify-center py-4 font-mono">
            <div className="text-4xl font-black text-amber-400">
              {q.overall_score.toFixed(1)}%
            </div>
            <div className="text-[11px] text-slate-400 mt-1 text-center">
              {q.formula_description}
            </div>
            <div className="grid grid-cols-2 gap-2 w-full mt-4 text-xs">
              <div className="p-2 rounded bg-railway-darkest border border-railway-border flex justify-between">
                <span className="text-slate-400">Total:</span>
                <span className="text-white font-bold">{q.total_records}</span>
              </div>
              <div className="p-2 rounded bg-railway-darkest border border-railway-border flex justify-between">
                <span className="text-emerald-400">Valid:</span>
                <span className="text-emerald-300 font-bold">{q.valid_records}</span>
              </div>
              <div className="p-2 rounded bg-railway-darkest border border-railway-border flex justify-between">
                <span className="text-rose-400">Invalid:</span>
                <span className="text-rose-300 font-bold">{q.invalid_records}</span>
              </div>
              <div className="p-2 rounded bg-railway-darkest border border-railway-border flex justify-between">
                <span className="text-amber-400">Duplicates:</span>
                <span className="text-amber-300 font-bold">{q.duplicate_records}</span>
              </div>
            </div>
          </div>
        </Card>

        <Card
          title="Quality Dimensions Breakdown"
          subtitle="Heuristic planning quality profile (non-certified)"
          icon={ShieldCheck}
          className="lg:col-span-2"
        >
          <div className="space-y-3">
            <ScoreBar label="Completeness (0.25 weight)" score={q.completeness_score} />
            <ScoreBar label="Validity (0.25 weight)" score={q.validity_score} />
            <ScoreBar label="Uniqueness (0.20 weight)" score={q.uniqueness_score} />
            <ScoreBar label="Referential Integrity (0.15 weight)" score={q.referential_integrity_score} />
            <ScoreBar label="Domain Consistency (0.15 weight)" score={q.consistency_score} />
          </div>
          <div className="mt-3 p-2.5 rounded bg-amber-950/20 border border-amber-900/50 text-[11px] font-mono text-amber-200/90">
            {q.disclaimer}
          </div>
        </Card>
      </div>

      <Card
        title={`Validation Rules Audit (${report.issues.length} Finding(s))`}
        subtitle={`${q.error_count} Error(s) · ${q.warning_count} Warning(s) · ${q.info_count} Info`}
        icon={AlertTriangle}
        action={
          <div className="flex items-center gap-1.5 text-[11px] font-mono">
            {['ALL', 'ERROR', 'WARNING', 'INFO'].map((sev) => (
              <button
                key={sev}
                type="button"
                onClick={() => setSeverityFilter(sev)}
                className={`px-2 py-1 rounded border transition-colors ${
                  severityFilter === sev
                    ? 'bg-amber-500/20 border-amber-500/60 text-amber-300'
                    : 'border-railway-border text-slate-400 hover:text-slate-200'
                }`}
              >
                {sev}
              </button>
            ))}
          </div>
        }
      >
        {issues.length === 0 ? (
          <div className="text-xs font-mono text-emerald-400 py-4 text-center">
            No validation issues matching filter '{severityFilter}'.
          </div>
        ) : (
          <div className="overflow-x-auto max-h-96 overflow-y-auto border border-railway-border rounded">
            <table className="w-full text-left text-xs font-mono">
              <thead className="sticky top-0 bg-railway-darkest border-b border-railway-border text-slate-400 uppercase text-[10px]">
                <tr>
                  <th className="py-2 px-3">Severity</th>
                  <th className="py-2 px-3">Rule ID</th>
                  <th className="py-2 px-3">Row / Record</th>
                  <th className="py-2 px-3">Field</th>
                  <th className="py-2 px-3">Message & Suggested Correction</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-railway-border/40">
                {issues.map((iss, idx) => (
                  <tr key={iss.id || idx} className="hover:bg-railway-card/30">
                    <td className="py-2 px-3">
                      <Badge
                        variant={
                          iss.severity === 'ERROR'
                            ? 'rose'
                            : iss.severity === 'WARNING'
                            ? 'amber'
                            : 'sky'
                        }
                        size="xs"
                      >
                        {iss.severity === 'ERROR' ? (
                          <AlertOctagon className="w-3 h-3" />
                        ) : iss.severity === 'WARNING' ? (
                          <AlertTriangle className="w-3 h-3" />
                        ) : (
                          <Info className="w-3 h-3" />
                        )}
                        {iss.severity}
                      </Badge>
                    </td>
                    <td className="py-2 px-3 text-slate-300 whitespace-nowrap">
                      <div>{iss.rule_id}</div>
                      <div className="text-[10px] text-slate-500">{iss.category}</div>
                    </td>
                    <td className="py-2 px-3 text-amber-300 whitespace-nowrap">
                      {iss.row_number ? `Row #${iss.row_number}` : 'Dataset'}
                      {iss.record_identifier ? ` (${iss.record_identifier})` : ''}
                    </td>
                    <td className="py-2 px-3 text-slate-300 whitespace-nowrap">
                      {iss.field_name || '-'}
                    </td>
                    <td className="py-2 px-3 font-sans text-slate-200">
                      <div>{iss.message}</div>
                      {iss.suggested_correction && (
                        <div className="text-[11px] font-mono text-emerald-400/90 mt-0.5">
                          Suggestion: {iss.suggested_correction}
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
