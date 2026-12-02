import React, { useState } from 'react';
import { ShieldAlert, Radar, Wrench, Play } from 'lucide-react';
import Card from '../common/Card';
import Button from '../common/Button';
import Badge from '../common/Badge';

export default function AnomalyAndAssetPanel({
  canPredict = false,
  indicators,
  onDetectAnomalies,
}) {
  const [anomalyRes, setAnomalyRes] = useState(null);
  const [customObs, setCustomObs] = useState({
    label: 'Live Probe Observation',
    delay_minutes: 68.0,
    prior_hour_density: 5,
    scheduled_duration_min: 180,
    active_maintenance_overlap: 1,
  });
  const [busy, setBusy] = useState(false);
  const [errMsg, setErrMsg] = useState(null);

  const handleRunDiagnostic = async (useCustom = false) => {
    setBusy(true);
    setErrMsg(null);
    try {
      const payload = useCustom
        ? {
            observations: [
              { label: 'Express Baseline (Normal)', delay_minutes: 5.0, prior_hour_density: 2, scheduled_duration_min: 240, active_maintenance_overlap: 0 },
              {
                label: customObs.label,
                delay_minutes: Number(customObs.delay_minutes),
                prior_hour_density: Number(customObs.prior_hour_density),
                scheduled_duration_min: Number(customObs.scheduled_duration_min),
                active_maintenance_overlap: Number(customObs.active_maintenance_overlap),
              },
            ],
          }
        : {};
      const res = await onDetectAnomalies(payload);
      setAnomalyRes(res);
    } catch (err) {
      setErrMsg(err.message || 'Anomaly detection failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      {errMsg && (
        <div className="p-3 rounded border border-rose-800 bg-rose-950/30 text-rose-300 text-xs font-mono">
          {errMsg}
        </div>
      )}

      {/* Predictive Maintenance Honest Boundary & Heuristic Indicators */}
      <Card
        title="Predictive Maintenance & Asset Health Assessment"
        subtitle="Explicit separation between heuristic maintenance frequency indicators and unsupported asset failure prediction"
        icon={Wrench}
        action={<Badge variant="amber" size="xs">HEURISTIC INDICATOR</Badge>}
      >
        {!indicators ? (
          <div className="text-xs font-mono text-slate-500">Loading database maintenance block statistics...</div>
        ) : (
          <div className="space-y-4 text-xs font-mono">
            <div className="p-3 rounded border border-amber-800/80 bg-amber-950/30 text-amber-200 flex items-start gap-2">
              <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
              <div>
                <div className="font-bold">
                  ASSET FAILURE PREDICTION STATUS: {indicators.status} (failure_prediction_supported = false)
                </div>
                <div className="text-amber-300/90 mt-1">
                  Missing Requirements: {(indicators.missing_data_requirements || []).join(' • ')}
                </div>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead className="border-b border-railway-border text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Section</th>
                    <th className="py-2 pr-3">Blocks</th>
                    <th className="py-2 pr-3">Total Min</th>
                    <th className="py-2 pr-3">High Priority</th>
                    <th className="py-2 pr-3">Heuristic Score</th>
                    <th className="py-2">Classification</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-railway-border/50">
                  {(indicators.section_indicators || []).map((sec) => (
                    <tr key={sec.section_code}>
                      <td className="py-2 pr-3 text-white font-semibold">{sec.section_code}</td>
                      <td className="py-2 pr-3 text-slate-300">{sec.total_blocks_requested}</td>
                      <td className="py-2 pr-3 text-slate-300">{sec.total_requested_minutes}m</td>
                      <td className="py-2 pr-3 text-slate-300">{sec.high_priority_blocks}</td>
                      <td className="py-2 pr-3 text-amber-300">{sec.heuristic_intensity_score} / 100 ({sec.intensity_level})</td>
                      <td className="py-2">
                        <Badge variant="amber" size="xs">{sec.classification_badge}</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Card>

      {/* Unsupervised Operational Anomaly Detection */}
      <Card
        title="Operational Anomaly Detection (IsolationForest)"
        subtitle="Flags congestion spikes, compounding maintenance delays, and abnormal operational outliers"
        icon={Radar}
        action={<Badge variant="sky" size="xs">SYNTHETIC EXPERIMENT</Badge>}
      >
        <div className="grid grid-cols-1 md:grid-cols-5 gap-2.5 text-xs font-mono mb-4 items-end">
          <div className="md:col-span-2">
            <label className="block text-slate-400 mb-1">Probe Observation Label</label>
            <input
              type="text"
              value={customObs.label}
              onChange={(e) => setCustomObs({ ...customObs, label: e.target.value })}
              className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Delay (min)</label>
            <input
              type="number"
              value={customObs.delay_minutes}
              onChange={(e) => setCustomObs({ ...customObs, delay_minutes: e.target.value })}
              className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Density</label>
            <input
              type="number"
              value={customObs.prior_hour_density}
              onChange={(e) => setCustomObs({ ...customObs, prior_hour_density: e.target.value })}
              className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
            />
          </div>
          <div className="flex gap-2">
            <Button type="button" variant="primary" size="sm" icon={Play} disabled={!canPredict || busy} onClick={() => handleRunDiagnostic(false)}>
              Run Corridor Scan
            </Button>
          </div>
        </div>

        <div className="mb-3">
          <Button type="button" variant="outline" size="sm" disabled={!canPredict || busy} onClick={() => handleRunDiagnostic(true)}>
            Test Custom Probe Against Normal Baseline
          </Button>
        </div>

        {anomalyRes && (
          <div className="space-y-2 text-xs font-mono">
            <div className="text-slate-300">
              Checked: <strong>{anomalyRes.total_checked}</strong> | Anomalies Flagged: <strong className="text-rose-400">{anomalyRes.anomaly_count}</strong> ({anomalyRes.model_uid})
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead className="border-b border-railway-border text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Observation</th>
                    <th className="py-2 pr-3">Severity</th>
                    <th className="py-2 pr-3">IF Score</th>
                    <th className="py-2">Top Deviation Drivers</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-railway-border/50">
                  {anomalyRes.results.map((r, idx) => (
                    <tr key={idx}>
                      <td className="py-2 pr-3 text-white">{r.label}</td>
                      <td className="py-2 pr-3">
                        <Badge variant={r.is_anomaly ? 'rose' : 'emerald'} size="xs">{r.severity}</Badge>
                      </td>
                      <td className="py-2 pr-3 text-slate-300">{r.anomaly_score}</td>
                      <td className="py-2 text-slate-400">
                        {(r.top_deviation_drivers || []).map((d) => `${d.feature} (z=${d.z_score})`).join(', ')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
