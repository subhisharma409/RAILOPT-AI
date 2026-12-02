import React from 'react';
import { History, CheckCircle2, XCircle, RotateCcw } from 'lucide-react';
import Card from '../common/Card';
import Badge from '../common/Badge';

export default function DatasetHistoryPanel({ history = [] }) {
  return (
    <Card
      title="Provenance & Ingestion Audit History"
      subtitle="Immutable transaction log of uploads, validations, approvals, imports, and rollbacks"
      icon={History}
    >
      {history.length === 0 ? (
        <div className="text-xs font-mono text-slate-400 py-6 text-center">
          No ingestion history entries available for this dataset.
        </div>
      ) : (
        <div className="overflow-x-auto border border-railway-border rounded">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="bg-railway-darkest border-b border-railway-border text-slate-400 uppercase text-[10px]">
                <th className="py-2 px-3">Timestamp</th>
                <th className="py-2 px-3">Action</th>
                <th className="py-2 px-3">Status</th>
                <th className="py-2 px-3">Actor</th>
                <th className="py-2 px-3">Counts (Imp / Skip / Rej)</th>
                <th className="py-2 px-3">Details / Error</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/40">
              {history.map((h) => (
                <tr key={h.id} className="hover:bg-railway-card/30">
                  <td className="py-2 px-3 text-slate-400 whitespace-nowrap">
                    {new Date(h.created_at).toLocaleString()}
                  </td>
                  <td className="py-2 px-3 text-amber-300 font-semibold">{h.action}</td>
                  <td className="py-2 px-3">
                    <Badge
                      variant={
                        h.status === 'SUCCESS'
                          ? 'emerald'
                          : h.status === 'ROLLED_BACK'
                          ? 'amber'
                          : 'rose'
                      }
                      size="xs"
                    >
                      {h.status === 'SUCCESS' ? (
                        <CheckCircle2 className="w-3 h-3" />
                      ) : h.status === 'ROLLED_BACK' ? (
                        <RotateCcw className="w-3 h-3" />
                      ) : (
                        <XCircle className="w-3 h-3" />
                      )}
                      {h.status}
                    </Badge>
                  </td>
                  <td className="py-2 px-3 text-slate-300">{h.actor_username || 'system'}</td>
                  <td className="py-2 px-3 text-slate-200">
                    {h.imported_record_count} / {h.skipped_record_count} / {h.rejected_record_count}
                  </td>
                  <td className="py-2 px-3 font-sans text-slate-300">
                    {h.error_message ? (
                      <span className="text-rose-300">{h.error_message}</span>
                    ) : h.import_strategy ? (
                      <span>
                        {h.import_strategy}
                        {h.target_scenario_id ? ` → ${h.target_scenario_id}` : ''}
                      </span>
                    ) : (
                      <span className="text-slate-400 font-mono text-[11px]">
                        {h.job_uid}
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
