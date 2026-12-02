import React from 'react';
import { Layers, Plus, Trash2, Play, CheckCircle2, AlertTriangle, AlertCircle, Clock } from 'lucide-react';
import Button from '../common/Button';
import Badge from '../common/Badge';
import { BLOCK_STATUSES } from '../../services/maintenanceBlockService';
import { formatDuration } from '../../utils/timeUtils';

export default function DraftManagementList({
  drafts = [],
  activeDraftId,
  onSelectDraft,
  onNewDraft,
  onDeleteDraft,
  onEvaluateDraft
}) {
  const getStatusBadge = (status) => {
    switch (status) {
      case BLOCK_STATUSES.FEASIBLE_CANDIDATE:
        return <Badge variant="success">FEASIBLE</Badge>;
      case BLOCK_STATUSES.CONFLICT_DETECTED:
        return <Badge variant="danger">CONFLICT</Badge>;
      case BLOCK_STATUSES.REQUIRES_REVIEW:
        return <Badge variant="warning">REVIEW</Badge>;
      case BLOCK_STATUSES.VALIDATION_ERROR:
        return <Badge variant="danger">ERROR</Badge>;
      default:
        return <Badge variant="default">DRAFT</Badge>;
    }
  };

  return (
    <div className="bg-[#111a2e] border border-[#20304f] rounded-lg p-4 shadow-md flex flex-col font-mono text-xs">
      <div className="flex items-center justify-between pb-3 mb-3 border-b border-[#20304f]">
        <div className="flex items-center gap-2 text-rail-amber font-semibold">
          <Layers className="w-4 h-4" />
          <span>MAINTENANCE DRAFTS ({drafts.length})</span>
        </div>
        {onNewDraft && (
          <Button
            size="sm"
            variant="outline"
            onClick={onNewDraft}
            className="flex items-center gap-1 text-xs py-1"
          >
            <Plus className="w-3.5 h-3.5 text-rail-amber" />
            <span>New Draft</span>
          </Button>
        )}
      </div>

      <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
        {drafts.length === 0 ? (
          <div className="text-center py-6 text-gray-500">
            No maintenance drafts created yet.
          </div>
        ) : (
          drafts.map((draft) => {
            const isSelected = draft.id === activeDraftId;
            return (
              <div
                key={draft.id}
                onClick={() => onSelectDraft(draft)}
                className={`p-3 rounded-md border transition-all cursor-pointer flex flex-col gap-2 ${
                  isSelected
                    ? 'border-rail-amber bg-[#16233f] shadow-sm'
                    : 'border-[#20304f] bg-[#0b1220] hover:border-gray-600'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-gray-200">{draft.title || 'Untitled Block'}</span>
                      <span className="text-[10px] text-gray-500">[{draft.block_code || draft.id}]</span>
                    </div>
                    <div className="text-[11px] text-gray-400 mt-0.5">
                      {draft.track_section_id} &bull; {draft.maintenance_type}
                    </div>
                  </div>
                  <div>{getStatusBadge(draft.status)}</div>
                </div>

                <div className="flex items-center justify-between text-[11px] text-gray-400 pt-1 border-t border-[#1a2640]">
                  <div className="flex items-center gap-2">
                    <Clock className="w-3.5 h-3.5 text-rail-amber" />
                    <span>{draft.start_time} - {draft.end_time}</span>
                    <span className="text-gray-500">({formatDuration(draft.requested_duration_minutes)})</span>
                  </div>

                  <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
                    {onEvaluateDraft && (
                      <button
                        onClick={() => onEvaluateDraft(draft)}
                        className="text-gray-400 hover:text-rail-amber p-1 transition-colors"
                        title="Evaluate Feasibility"
                      >
                        <Play className="w-3.5 h-3.5" />
                      </button>
                    )}
                    {onDeleteDraft && (
                      <button
                        onClick={() => {
                          if (window.confirm(`Delete draft "${draft.title}"?`)) {
                            onDeleteDraft(draft.id);
                          }
                        }}
                        className="text-gray-400 hover:text-rose-400 p-1 transition-colors"
                        title="Delete Draft"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
