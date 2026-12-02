import React, { useState } from 'react';
import { Clock, AlertTriangle, Play, Layers } from 'lucide-react';
import Card from '../common/Card';
import Button from '../common/Button';
import Badge from '../common/Badge';

const TRACK_SECTIONS = [
  'SEC-NDLS-GZB-UP',
  'SEC-NDLS-GZB-DN',
  'SEC-GZB-CNB-UP',
  'SEC-GZB-CNB-DN',
  'SEC-GZB-YARD-LOOP',
];

export default function DelayRiskPanel({
  scenarios = [],
  canPredict = false,
  onPredictTrainDelay,
  onPredictScenario,
}) {
  const [form, setForm] = useState({
    train_number: '12001',
    category: 'Express',
    priority: 'High',
    track_section: 'SEC-NDLS-GZB-UP',
    departure_time: '08:00',
    arrival_time: '12:30',
    day_of_week: 2,
    prior_hour_density: 3,
    active_maintenance_overlap: 1,
  });
  const [scenarioCode, setScenarioCode] = useState(scenarios[0]?.scenario_id || 'SCEN-01');
  const [scenarioMaint, setScenarioMaint] = useState(0);
  const [result, setResult] = useState(null);
  const [scenarioRes, setScenarioRes] = useState(null);
  const [busy, setBusy] = useState(false);
  const [errMsg, setErrMsg] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrMsg(null);
    try {
      const res = await onPredictTrainDelay({
        ...form,
        day_of_week: Number(form.day_of_week),
        prior_hour_density: Number(form.prior_hour_density),
        active_maintenance_overlap: Number(form.active_maintenance_overlap),
      });
      setResult(res);
    } catch (err) {
      setErrMsg(err.message || 'Delay prediction failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleScenarioScore = async () => {
    setBusy(true);
    setErrMsg(null);
    try {
      const res = await onPredictScenario({
        scenario_code: scenarioCode,
        active_maintenance_overlap: Number(scenarioMaint),
      });
      setScenarioRes(res);
    } catch (err) {
      setErrMsg(err.message || 'Scenario delay scoring failed.');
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

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card
          title="Single-Train Delay & Disruption Risk Predictor"
          subtitle="Point forecast with empirical 80% prediction interval and local driver sensitivity"
          icon={Clock}
          action={<Badge variant="sky" size="xs">SYNTHETIC EXPERIMENT</Badge>}
        >
          <form onSubmit={handleSubmit} className="space-y-3 text-xs font-mono">
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
              <div>
                <label className="block text-slate-400 mb-1">Train Number</label>
                <input
                  type="text"
                  value={form.train_number}
                  onChange={(e) => setForm({ ...form, train_number: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Category</label>
                <select
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                >
                  <option value="Express">Express</option>
                  <option value="Passenger">Passenger</option>
                  <option value="Freight">Freight</option>
                  <option value="Special">Special</option>
                </select>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Priority</label>
                <select
                  value={form.priority}
                  onChange={(e) => setForm({ ...form, priority: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                >
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
              </div>
              <div className="sm:col-span-2">
                <label className="block text-slate-400 mb-1">Track Section</label>
                <select
                  value={form.track_section}
                  onChange={(e) => setForm({ ...form, track_section: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                >
                  {TRACK_SECTIONS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Prior 2h Density</label>
                <input
                  type="number"
                  min="0"
                  max="30"
                  value={form.prior_hour_density}
                  onChange={(e) => setForm({ ...form, prior_hour_density: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Departure (HH:MM)</label>
                <input
                  type="text"
                  value={form.departure_time}
                  onChange={(e) => setForm({ ...form, departure_time: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Arrival (HH:MM)</label>
                <input
                  type="text"
                  value={form.arrival_time}
                  onChange={(e) => setForm({ ...form, arrival_time: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Maint Overlap</label>
                <select
                  value={form.active_maintenance_overlap}
                  onChange={(e) => setForm({ ...form, active_maintenance_overlap: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                >
                  <option value={0}>0 (Clear)</option>
                  <option value={1}>1 (Active Block)</option>
                </select>
              </div>
            </div>
            <div className="pt-1 flex justify-end">
              <Button type="submit" variant="primary" size="sm" icon={Play} disabled={!canPredict || busy}>
                {busy ? 'Predicting...' : 'Predict Delay & Risk'}
              </Button>
            </div>
          </form>
        </Card>

        <Card
          title="Prediction Output, Uncertainty & Feature Drivers"
          subtitle="Calibrated intervals and local feature sensitivity contributions"
          icon={AlertTriangle}
        >
          {!result ? (
            <div className="p-6 text-center text-xs font-mono text-slate-500">
              Submit a train query (requires active promoted TRAIN_DELAY model) to inspect prediction interval and local drivers.
            </div>
          ) : (
            <div className="space-y-3 text-xs font-mono">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Badge variant="sky" size="xs">{result.classification_badge}</Badge>
                <span className="text-slate-400">Model: {result.model_uid} ({result.algorithm_name})</span>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="p-3 rounded bg-railway-darkest border border-railway-border">
                  <div className="text-slate-400 text-[10px]">PREDICTED DELAY</div>
                  <div className="text-2xl font-bold text-amber-300 mt-0.5">
                    {result.predicted_delay_minutes} min
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    80% Interval: [{result.uncertainty?.lower_bound ?? 'N/A'}, {result.uncertainty?.upper_bound ?? 'N/A'}] min
                  </div>
                </div>
                <div className="p-3 rounded bg-railway-darkest border border-railway-border">
                  <div className="text-slate-400 text-[10px]">DISRUPTION RISK CLASS</div>
                  {result.disruption_risk ? (
                    <>
                      <div className="mt-1">
                        <Badge
                          variant={
                            result.disruption_risk.predicted_class === 'HIGH'
                              ? 'rose'
                              : result.disruption_risk.predicted_class === 'MEDIUM'
                                ? 'amber'
                                : 'emerald'
                          }
                          size="sm"
                        >
                          {result.disruption_risk.predicted_class}
                        </Badge>
                      </div>
                      <div className="text-[10px] text-slate-400 mt-1.5">
                        Confidence: {(result.disruption_risk.uncertainty?.max_probability * 100).toFixed(1)}%
                      </div>
                    </>
                  ) : (
                    <div className="text-slate-500 mt-2">DISRUPTION_RISK model not promoted</div>
                  )}
                </div>
              </div>

              {result.warnings?.length > 0 && (
                <div className="p-2 rounded border border-amber-800 bg-amber-950/30 text-amber-300 text-[11px]">
                  {result.warnings.map((w, idx) => <div key={idx}>{w}</div>)}
                </div>
              )}

              <div>
                <div className="text-slate-400 text-[10px] uppercase mb-1">Top Local Prediction Drivers</div>
                <div className="space-y-1">
                  {(result.explanation || []).slice(0, 4).map((d) => (
                    <div key={d.feature} className="flex items-center justify-between bg-railway-darkest px-2 py-1 rounded border border-railway-border/60">
                      <span className="text-slate-300">{d.feature} = <strong className="text-white">{String(d.input_value)}</strong></span>
                      <span className={d.local_effect > 0 ? 'text-rose-400' : d.local_effect < 0 ? 'text-emerald-400' : 'text-slate-400'}>
                        {d.local_effect > 0 ? '+' : ''}{d.local_effect}m (imp {(d.global_importance_share * 100).toFixed(1)}%)
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </Card>
      </div>

      <Card
        title="Scenario Timetable Batch Delay Assessment"
        subtitle="Scores persisted PostgreSQL scenario trains cleanly using promoted ML models without altering timetable data"
        icon={Layers}
      >
        <div className="flex flex-wrap items-end gap-3 text-xs font-mono mb-4">
          <div>
            <label className="block text-slate-400 mb-1">Scenario</label>
            <select
              value={scenarioCode}
              onChange={(e) => setScenarioCode(e.target.value)}
              className="bg-railway-darkest border border-railway-border rounded px-2.5 py-1.5 text-slate-200"
            >
              {scenarios.map((s) => (
                <option key={s.id} value={s.scenario_id || s.id}>
                  {s.name} ({s.scenario_id || s.id})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Simulated Block Overlap</label>
            <select
              value={scenarioMaint}
              onChange={(e) => setScenarioMaint(e.target.value)}
              className="bg-railway-darkest border border-railway-border rounded px-2.5 py-1.5 text-slate-200"
            >
              <option value={0}>Normal Operations (0)</option>
              <option value={1}>Active Track Possession (1)</option>
            </select>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={handleScenarioScore} disabled={!canPredict || busy}>
            Score Scenario Trains
          </Button>
        </div>

        {scenarioRes && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="border-b border-railway-border text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Train</th>
                  <th className="py-2 pr-3">Category / Priority</th>
                  <th className="py-2 pr-3">Predicted Delay</th>
                  <th className="py-2 pr-3">80% Uncertainty Band</th>
                  <th className="py-2">Risk Class</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-railway-border/50">
                {scenarioRes.predictions.map((p) => (
                  <tr key={p.prediction_uid}>
                    <td className="py-2 pr-3 text-white font-semibold">{p.train_number} ({p.train_name})</td>
                    <td className="py-2 pr-3 text-slate-300">{p.category} / {p.priority}</td>
                    <td className="py-2 pr-3 text-amber-300 font-bold">{p.predicted_delay_minutes}m</td>
                    <td className="py-2 pr-3 text-slate-400">
                      [{p.uncertainty?.lower_bound}m, {p.uncertainty?.upper_bound}m]
                    </td>
                    <td className="py-2">
                      {p.disruption_risk ? (
                        <Badge
                          variant={p.disruption_risk.predicted_class === 'HIGH' ? 'rose' : p.disruption_risk.predicted_class === 'MEDIUM' ? 'amber' : 'emerald'}
                          size="xs"
                        >
                          {p.disruption_risk.predicted_class}
                        </Badge>
                      ) : 'N/A'}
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
