import React, { useState } from 'react';
import { Database, CheckCircle2, Archive, Activity } from 'lucide-react';
import Card from '../common/Card';
import Button from '../common/Button';
import Badge from '../common/Badge';

export default function RegistryMonitoringPanel({
  models = [],
  predictions = [],
  isAdmin = false,
  canRecordOutcome = false,
  onTrainSingle,
  onPromoteModel,
  onArchiveModel,
  onCheckMonitoring,
  onRecordOutcome,
}) {
  const [selectedTask, setSelectedTask] = useState('TRAIN_DELAY');
  const [monitorReport, setMonitorReport] = useState(null);
  const [outcomePredUid, setOutcomePredUid] = useState('');
  const [outcomeVal, setOutcomeVal] = useState('14.5');
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const [errMsg, setErrMsg] = useState(null);

  const runAction = async (fn, successMsg) => {
    setBusy(true);
    setErrMsg(null);
    setMsg(null);
    try {
      const res = await fn();
      if (successMsg) setMsg(successMsg);
      return res;
    } catch (err) {
      setErrMsg(err.message || 'Operation failed.');
      return null;
    } finally {
      setBusy(false);
    }
  };

  const renderMetricSummary = (m) => {
    const met = m.metrics_json || {};
    const base = m.baseline_metrics_json || {};
    if (m.task_type === 'DISRUPTION_RISK') {
      return `F1=${met.f1_weighted} vs Base ${base.f1_weighted} | ROC-AUC=${met.roc_auc_ovr_weighted}`;
    }
    if (m.task_type === 'ANOMALY_DETECTION') {
      return `F1=${met.f1} vs Z-Base ${base.f1} | Prec=${met.precision}`;
    }
    return `MAE=${met.mae} vs Base ${base.mae} | RMSE=${met.rmse}`;
  };

  return (
    <div className="space-y-6">
      {msg && <div className="p-3 rounded border border-emerald-800 bg-emerald-950/30 text-emerald-300 text-xs font-mono">{msg}</div>}
      {errMsg && <div className="p-3 rounded border border-rose-800 bg-rose-950/30 text-rose-300 text-xs font-mono">{errMsg}</div>}

      <Card
        title="ML Model Registry, Baseline Evaluation & Promotion"
        subtitle="SHA-256 verified artifacts; newly trained models remain EVALUATED until explicit ADMIN promotion"
        icon={Database}
        action={
          isAdmin && (
            <div className="flex items-center gap-2">
              <select
                value={selectedTask}
                onChange={(e) => setSelectedTask(e.target.value)}
                className="bg-railway-darkest border border-railway-border rounded px-2 py-1 text-xs font-mono text-slate-200"
              >
                <option value="TRAIN_DELAY">TRAIN_DELAY</option>
                <option value="TRAFFIC_DENSITY">TRAFFIC_DENSITY</option>
                <option value="MAINTENANCE_IMPACT">MAINTENANCE_IMPACT</option>
                <option value="DISRUPTION_RISK">DISRUPTION_RISK</option>
                <option value="ANOMALY_DETECTION">ANOMALY_DETECTION</option>
              </select>
              <Button
                type="button"
                variant="primary"
                size="sm"
                disabled={busy}
                onClick={() => runAction(() => onTrainSingle(selectedTask), `Trained & registered ${selectedTask} experiment model.`)}
              >
                Train Task (ADMIN)
              </Button>
            </div>
          )
        }
      >
        {models.length === 0 ? (
          <div className="p-6 text-center text-xs font-mono text-slate-500">
            No ML models registered yet. Sign in as ADMIN to train reproducible synthetic experiment models.
          </div>
        ) : (
          <div className="overflow-x-auto text-xs font-mono">
            <table className="w-full text-left">
              <thead className="border-b border-railway-border text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Model UID / Ver</th>
                  <th className="py-2 pr-3">Task / Algorithm</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Held-Out Test vs Baseline</th>
                  <th className="py-2 pr-3">Artifact SHA-256</th>
                  <th className="py-2">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-railway-border/50">
                {models.map((m) => (
                  <tr key={m.model_uid}>
                    <td className="py-2 pr-3">
                      <div className="text-white font-semibold">{m.model_uid}</div>
                      <div className="text-[10px] text-slate-400">{m.model_version} • {m.classification_badge}</div>
                    </td>
                    <td className="py-2 pr-3">
                      <div className="text-sky-300">{m.task_type}</div>
                      <div className="text-[10px] text-slate-400">{m.algorithm_name}</div>
                    </td>
                    <td className="py-2 pr-3">
                      <Badge
                        variant={m.status === 'ACTIVE' ? 'emerald' : m.status === 'ARCHIVED' ? 'slate' : 'amber'}
                        size="xs"
                      >
                        {m.status}
                      </Badge>
                    </td>
                    <td className="py-2 pr-3 text-slate-300">{renderMetricSummary(m)}</td>
                    <td className="py-2 pr-3 text-[10px] text-slate-400">{m.artifact_sha256.slice(0, 14)}...</td>
                    <td className="py-2 flex flex-wrap gap-1.5">
                      {isAdmin && m.status !== 'ACTIVE' && (
                        <Button
                          type="button"
                          variant="primary"
                          size="sm"
                          icon={CheckCircle2}
                          disabled={busy}
                          onClick={() => runAction(() => onPromoteModel(m.model_uid), `Promoted ${m.model_uid} to ACTIVE.`)}
                        >
                          Promote
                        </Button>
                      )}
                      {isAdmin && m.status !== 'ARCHIVED' && (
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          icon={Archive}
                          disabled={busy}
                          onClick={() => runAction(() => onArchiveModel(m.model_uid), `Archived ${m.model_uid}.`)}
                        >
                          Archive
                        </Button>
                      )}
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        icon={Activity}
                        disabled={busy}
                        onClick={async () => {
                          const r = await runAction(() => onCheckMonitoring(m.model_uid));
                          if (r) setMonitorReport(r);
                        }}
                      >
                        Drift Check
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {monitorReport && (
        <Card
          title={`Drift & Post-Hoc Monitoring: ${monitorReport.model_uid}`}
          subtitle="Tracks feature PSI/mean-shift drift and actual outcome prediction accuracy"
          icon={Activity}
          action={
            <Badge
              variant={monitorReport.drift_status === 'NORMAL' ? 'emerald' : monitorReport.drift_status.includes('WARNING') ? 'rose' : 'amber'}
              size="xs"
            >
              {monitorReport.drift_status}
            </Badge>
          }
        >
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs font-mono">
            <div className="p-3 rounded bg-railway-darkest border border-railway-border">
              <div className="text-slate-400 text-[10px]">LIVE PREDICTIONS</div>
              <div className="text-xl font-bold text-white">{monitorReport.prediction_count}</div>
              <div className="text-slate-400 mt-1">Actual Outcomes Recorded: {monitorReport.actual_outcome_count}</div>
            </div>
            <div className="p-3 rounded bg-railway-darkest border border-railway-border">
              <div className="text-slate-400 text-[10px]">DATA DRIFT (PSI / Z)</div>
              <div>Max PSI: <strong className="text-amber-300">{monitorReport.drift_metrics_json?.max_psi ?? 'N/A'}</strong></div>
              <div>Max Z-Shift: <strong className="text-sky-300">{monitorReport.drift_metrics_json?.max_mean_shift_z ?? 'N/A'}</strong></div>
            </div>
            <div className="p-3 rounded bg-railway-darkest border border-railway-border">
              <div className="text-slate-400 text-[10px]">POST-HOC ACCURACY</div>
              <div>Status: <strong className="text-white">{monitorReport.post_hoc_metrics_json?.status}</strong></div>
              {monitorReport.post_hoc_metrics_json?.post_hoc_mae !== undefined && (
                <div>Actual MAE: <strong className="text-emerald-400">{monitorReport.post_hoc_metrics_json.post_hoc_mae}</strong></div>
              )}
            </div>
          </div>
          {monitorReport.alerts_json?.length > 0 && (
            <div className="mt-3 p-2 rounded border border-amber-800 bg-amber-950/30 text-amber-300 text-xs font-mono">
              {monitorReport.alerts_json.join(' | ')}
            </div>
          )}
        </Card>
      )}

      {/* Post-Hoc Actual Outcome Feedback */}
      <Card
        title="Post-Hoc Actual Outcome Feedback & Prediction Audit Log"
        subtitle="Record real observed outcomes against past predictions to measure honest live error"
      >
        {canRecordOutcome && predictions.length > 0 && (
          <div className="flex flex-wrap items-end gap-3 mb-4 text-xs font-mono">
            <div>
              <label className="block text-slate-400 mb-1">Prediction UID</label>
              <select
                value={outcomePredUid || predictions[0]?.prediction_uid || ''}
                onChange={(e) => setOutcomePredUid(e.target.value)}
                className="bg-railway-darkest border border-railway-border rounded px-2.5 py-1.5 text-slate-200"
              >
                {predictions.slice(0, 15).map((p) => (
                  <option key={p.prediction_uid} value={p.prediction_uid}>
                    {p.prediction_uid} ({p.task_type})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Observed Actual Value</label>
              <input
                type="text"
                value={outcomeVal}
                onChange={(e) => setOutcomeVal(e.target.value)}
                className="bg-railway-darkest border border-railway-border rounded px-2.5 py-1.5 text-slate-200"
              />
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={busy}
              onClick={() =>
                runAction(
                  () => onRecordOutcome(outcomePredUid || predictions[0].prediction_uid, isNaN(Number(outcomeVal)) ? outcomeVal : Number(outcomeVal)),
                  'Actual outcome recorded and post-hoc error computed.'
                )
              }
            >
              Record Actual Outcome
            </Button>
          </div>
        )}

        <div className="overflow-x-auto text-xs font-mono">
          <table className="w-full text-left">
            <thead className="border-b border-railway-border text-slate-400">
              <tr>
                <th className="py-2 pr-3">Prediction UID</th>
                <th className="py-2 pr-3">Task / Entity</th>
                <th className="py-2 pr-3">Classification</th>
                <th className="py-2 pr-3">Actual Recorded</th>
                <th className="py-2">Error Summary</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-railway-border/50">
              {predictions.slice(0, 10).map((p) => (
                <tr key={p.prediction_uid}>
                  <td className="py-2 pr-3 text-white">{p.prediction_uid}</td>
                  <td className="py-2 pr-3 text-slate-300">{p.task_type} ({p.entity_reference || '-'})</td>
                  <td className="py-2 pr-3"><Badge variant="sky" size="xs">{p.classification_badge}</Badge></td>
                  <td className="py-2 pr-3 text-slate-300">
                    {p.actual_outcome_json ? String(p.actual_outcome_json.actual_value) : 'Pending'}
                  </td>
                  <td className="py-2 text-amber-300">
                    {p.actual_error_json ? JSON.stringify(p.actual_error_json) : '-'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
