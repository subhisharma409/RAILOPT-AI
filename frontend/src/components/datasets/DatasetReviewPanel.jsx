import React, { useState } from 'react';
import { CheckCircle2, XCircle, Database, AlertTriangle, RefreshCw } from 'lucide-react';
import Card from '../common/Card';
import Button from '../common/Button';
import Badge from '../common/Badge';

export default function DatasetReviewPanel({
  dataset,
  preview,
  scenarios = [],
  canApproveOrImport = false,
  onApprove,
  onReject,
  onImport,
  onRevalidate,
  isBusy = false,
}) {
  const [approvalNotes, setApprovalNotes] = useState('');
  const [rejectionReason, setRejectionReason] = useState('');
  const [importStrategy, setImportStrategy] = useState('CREATE_NEW_SCENARIO');
  const [targetScenarioId, setTargetScenarioId] = useState(scenarios[0]?.scenario_id || scenarios[0]?.id || 'SCEN-01');
  const [newScenarioName, setNewScenarioName] = useState('');
  const [actionResult, setActionResult] = useState(null);
  const [actionError, setActionError] = useState(null);

  if (!dataset) {
    return (
      <Card title="Review, Approval & Railway Workflow Integration" icon={CheckCircle2}>
        <div className="text-xs font-mono text-slate-400 py-6 text-center">
          Select a dataset to review validation results, approve/reject, and persist records into PostgreSQL workflows.
        </div>
      </Card>
    );
  }

  const canApprove = preview?.can_approve ?? (dataset.invalid_record_count === 0 && dataset.status !== 'IMPORTED' && dataset.status !== 'REJECTED');
  const blockingReason = preview?.blocking_reason;

  const handleApproveClick = async () => {
    setActionError(null);
    setActionResult(null);
    try {
      await onApprove(dataset.dataset_uid, approvalNotes || null);
      setActionResult('Dataset approved and unlocked for transactional persistence.');
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleRejectClick = async () => {
    setActionError(null);
    setActionResult(null);
    if (!rejectionReason.trim() || rejectionReason.trim().length < 3) {
      setActionError('Please enter a rejection reason (minimum 3 characters).');
      return;
    }
    try {
      await onReject(dataset.dataset_uid, rejectionReason.trim());
      setActionResult('Dataset marked REJECTED with audit trail recorded.');
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleImportClick = async () => {
    setActionError(null);
    setActionResult(null);
    try {
      const res = await onImport(dataset.dataset_uid, {
        import_strategy: importStrategy,
        target_scenario_id: importStrategy === 'CREATE_NEW_SCENARIO' ? null : targetScenarioId,
        new_scenario_name: newScenarioName.trim() || `${dataset.name} (${dataset.version})`,
        corridor_name: 'Northern Corridor (NDLS - CNB)',
      });
      setActionResult(res.message);
    } catch (err) {
      setActionError(err.message);
    }
  };

  return (
    <Card
      title="Dataset Governance, Approval & Workflow Persistence"
      subtitle={`Dataset ${dataset.dataset_uid} · Current Status: ${dataset.status}`}
      icon={Database}
      action={
        <Badge
          variant={
            dataset.status === 'IMPORTED' || dataset.status === 'APPROVED'
              ? 'emerald'
              : dataset.status === 'REJECTED' || dataset.status === 'VALIDATION_FAILED'
              ? 'rose'
              : 'amber'
          }
          size="xs"
        >
          {dataset.status}
        </Badge>
      }
    >
      <div className="space-y-4 font-mono text-xs">
        {!canApproveOrImport && (
          <div className="p-3 rounded border border-amber-800/80 bg-amber-950/30 text-amber-200 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
            <span>Approval, rejection, and workflow import require CONTROLLER or ADMIN authorization.</span>
          </div>
        )}

        {blockingReason && dataset.status !== 'APPROVED' && dataset.status !== 'IMPORTED' && (
          <div className="p-3 rounded border border-rose-800/80 bg-rose-950/30 text-rose-200 flex items-start gap-2">
            <XCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
            <div>
              <div className="font-bold text-rose-300">Approval Blocked</div>
              <div>{blockingReason}</div>
            </div>
          </div>
        )}

        {actionError && (
          <div className="p-3 rounded border border-rose-800/80 bg-rose-950/30 text-rose-300">
            {actionError}
          </div>
        )}

        {actionResult && (
          <div className="p-3 rounded border border-emerald-800/80 bg-emerald-950/30 text-emerald-300">
            {actionResult}
          </div>
        )}

        {/* Step 1: Review & Approve / Reject */}
        {dataset.status !== 'APPROVED' && dataset.status !== 'IMPORTED' && (
          <div className="p-4 rounded bg-railway-darkest border border-railway-border space-y-3">
            <div className="text-slate-200 font-semibold uppercase tracking-wider text-[11px]">
              Step 1 — Controller Review & Decision
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-400 mb-1">Approval Notes (Optional)</label>
                <input
                  type="text"
                  value={approvalNotes}
                  onChange={(e) => setApprovalNotes(e.target.value)}
                  placeholder="Verified timetable against corridor speed limits"
                  className="w-full bg-railway-surface border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
                  disabled={!canApproveOrImport || isBusy}
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Rejection Reason (Required if Rejecting)</label>
                <input
                  type="text"
                  value={rejectionReason}
                  onChange={(e) => setRejectionReason(e.target.value)}
                  placeholder="Explain validation or operational discrepancy..."
                  className="w-full bg-railway-surface border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
                  disabled={!canApproveOrImport || isBusy}
                />
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <Button
                variant="primary"
                size="sm"
                icon={CheckCircle2}
                disabled={!canApproveOrImport || !canApprove || isBusy}
                onClick={handleApproveClick}
              >
                Approve Dataset
              </Button>
              <Button
                variant="danger"
                size="sm"
                icon={XCircle}
                disabled={!canApproveOrImport || dataset.status === 'REJECTED' || isBusy}
                onClick={handleRejectClick}
              >
                Reject Dataset
              </Button>
              <Button
                variant="outline"
                size="sm"
                icon={RefreshCw}
                disabled={isBusy}
                onClick={() => onRevalidate(dataset.dataset_uid)}
              >
                Re-Run Validation
              </Button>
            </div>
          </div>
        )}

        {/* Step 2: Controlled Workflow Persistence */}
        {dataset.status === 'APPROVED' && (
          <div className="p-4 rounded bg-railway-darkest border border-emerald-800/60 space-y-3">
            <div className="text-emerald-300 font-semibold uppercase tracking-wider text-[11px]">
              Step 2 — Controlled Integration into Railway Workflows ({dataset.dataset_category})
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-400 mb-1">Import Strategy</label>
                <select
                  aria-label="Import Strategy"
                  value={importStrategy}
                  onChange={(e) => setImportStrategy(e.target.value)}
                  className="w-full bg-railway-surface border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
                  disabled={!canApproveOrImport || isBusy}
                >
                  {dataset.dataset_category === 'TRAIN_TIMETABLE' && (
                    <option value="CREATE_NEW_SCENARIO">Create New Timetable Scenario</option>
                  )}
                  <option value="IMPORT_INTO_SCENARIO">Import Non-Conflicting into Target</option>
                  <option value="MERGE_COMPATIBLE">Merge Compatible Records (Update Existing)</option>
                  <option value="REJECT_CONFLICTS">Strict: Reject Entire Import on Any Conflict</option>
                </select>
              </div>

              {dataset.dataset_category === 'TRAIN_TIMETABLE' && importStrategy === 'CREATE_NEW_SCENARIO' ? (
                <div>
                  <label className="block text-slate-400 mb-1">New Scenario Name</label>
                  <input
                    type="text"
                    value={newScenarioName}
                    onChange={(e) => setNewScenarioName(e.target.value)}
                    placeholder={`${dataset.name} (${dataset.version})`}
                    className="w-full bg-railway-surface border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
                    disabled={!canApproveOrImport || isBusy}
                  />
                </div>
              ) : dataset.dataset_category === 'TRAIN_TIMETABLE' ? (
                <div>
                  <label className="block text-slate-400 mb-1">Target Existing Scenario</label>
                  <select
                    aria-label="Target Existing Scenario"
                    value={targetScenarioId}
                    onChange={(e) => setTargetScenarioId(e.target.value)}
                    className="w-full bg-railway-surface border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
                    disabled={!canApproveOrImport || isBusy}
                  >
                    {scenarios.map((s) => (
                      <option key={s.id} value={s.scenario_id || s.id}>
                        {s.name} ({s.scenario_id || s.id})
                      </option>
                    ))}
                  </select>
                </div>
              ) : null}
            </div>

            <div className="flex items-center justify-between pt-1">
              <span className="text-[11px] text-slate-400">
                Transaction-safe persistence: rolls back automatically if any conflict or DB constraint fails.
              </span>
              <Button
                variant="primary"
                size="sm"
                icon={Database}
                disabled={!canApproveOrImport || isBusy}
                onClick={handleImportClick}
              >
                {isBusy ? 'Persisting...' : 'Persist to PostgreSQL Workflows'}
              </Button>
            </div>
          </div>
        )}

        {dataset.status === 'IMPORTED' && (
          <div className="p-4 rounded bg-emerald-950/20 border border-emerald-800/70 text-emerald-200 space-y-1">
            <div className="font-bold flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              Dataset Persisted to PostgreSQL
            </div>
            <div>
              Strategy: <span className="text-white">{dataset.import_strategy}</span>
              {dataset.target_scenario_id ? ` · Target Scenario: ${dataset.target_scenario_id}` : ''}
            </div>
            <div className="text-[11px] text-emerald-300/80">
              Imported records are now live in Section Controller, Operations, Passenger Information, and Optimization dashboards.
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}
