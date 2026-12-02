import React, { useState } from 'react';
import { Table2, ArrowRightLeft, AlertCircle, CheckCircle2 } from 'lucide-react';
import Card from '../common/Card';
import Badge from '../common/Badge';

export default function DatasetPreviewPanel({ preview }) {
  const [viewMode, setViewMode] = useState('normalized'); // 'normalized' | 'raw'

  if (!preview) {
    return (
      <Card title="Dataset Preview & Field Mappings" icon={Table2}>
        <div className="text-xs font-mono text-slate-400 py-6 text-center">
          Select a dataset above to inspect detected columns, canonical mappings, and normalized records.
        </div>
      </Card>
    );
  }

  const mappedEntries = Object.entries(preview.field_mappings || {});
  const displayCols =
    viewMode === 'normalized'
      ? Array.from(new Set(preview.rows.flatMap((r) => Object.keys(r.normalized_data || {}))))
      : preview.detected_columns || [];

  return (
    <div className="space-y-4">
      <Card
        title="Detected Schema & Canonical Field Mappings"
        subtitle={`Dataset ${preview.dataset_uid} · ${preview.file_format} · ${preview.total_records} total record(s)`}
        icon={ArrowRightLeft}
        action={
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setViewMode('normalized')}
              className={`px-2.5 py-1 rounded text-[11px] font-mono border transition-colors ${
                viewMode === 'normalized'
                  ? 'bg-amber-500/20 border-amber-500/60 text-amber-300'
                  : 'border-railway-border text-slate-400 hover:text-slate-200'
              }`}
            >
              Canonical Normalized
            </button>
            <button
              type="button"
              onClick={() => setViewMode('raw')}
              className={`px-2.5 py-1 rounded text-[11px] font-mono border transition-colors ${
                viewMode === 'raw'
                  ? 'bg-amber-500/20 border-amber-500/60 text-amber-300'
                  : 'border-railway-border text-slate-400 hover:text-slate-200'
              }`}
            >
              Original Raw Input
            </button>
          </div>
        }
      >
        <div className="flex flex-wrap gap-2 mb-4">
          {mappedEntries.length > 0 ? (
            mappedEntries.map(([src, target]) => (
              <div
                key={src}
                className="px-2.5 py-1 rounded bg-railway-darkest border border-railway-border text-[11px] font-mono flex items-center gap-1.5"
              >
                <span className="text-slate-400">{src}</span>
                <span className="text-amber-400">→</span>
                <span className="text-emerald-300 font-semibold">{target}</span>
              </div>
            ))
          ) : (
            <span className="text-xs font-mono text-rose-400">
              No source columns matched canonical {preview.dataset_category} fields.
            </span>
          )}
        </div>

        {/* Preview Rows Table */}
        <div className="overflow-x-auto border border-railway-border rounded">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="bg-railway-darkest border-b border-railway-border text-slate-400 uppercase text-[10px]">
                <th className="py-2 px-2.5">Row</th>
                <th className="py-2 px-2.5">Status</th>
                {displayCols.map((col) => (
                  <th key={col} className="py-2 px-2.5 whitespace-nowrap">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/40">
              {preview.rows.map((row) => {
                const recordObj = viewMode === 'normalized' ? row.normalized_data : row.raw_data;
                const issueFields = new Set((row.issues || []).map((i) => i.field_name).filter(Boolean));
                const badgeVar =
                  row.status === 'ERROR' ? 'rose' : row.status === 'WARNING' ? 'amber' : 'emerald';

                return (
                  <tr
                    key={row.row_number}
                    className={
                      row.status === 'ERROR'
                        ? 'bg-rose-950/15'
                        : row.status === 'WARNING'
                        ? 'bg-amber-950/10'
                        : 'hover:bg-railway-card/30'
                    }
                  >
                    <td className="py-2 px-2.5 text-slate-400">#{row.row_number}</td>
                    <td className="py-2 px-2.5">
                      <Badge variant={badgeVar} size="xs">
                        {row.status === 'VALID' ? (
                          <CheckCircle2 className="w-3 h-3" />
                        ) : (
                          <AlertCircle className="w-3 h-3" />
                        )}
                        {row.status}
                      </Badge>
                    </td>
                    {displayCols.map((col) => {
                      const val = recordObj?.[col];
                      const isMissing = val === null || val === undefined || String(val).trim() === '';
                      const hasFieldIssue = issueFields.has(col);
                      return (
                        <td
                          key={col}
                          className={`py-2 px-2.5 whitespace-nowrap ${
                            hasFieldIssue
                              ? 'text-rose-300 bg-rose-950/30 font-semibold'
                              : isMissing
                              ? 'text-amber-400/70 italic'
                              : 'text-slate-200'
                          }`}
                          title={
                            hasFieldIssue
                              ? row.issues
                                  .filter((i) => i.field_name === col)
                                  .map((i) => i.message)
                                  .join(' | ')
                              : undefined
                          }
                        >
                          {isMissing ? 'MISSING' : String(val)}
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
