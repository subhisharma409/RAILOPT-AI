import React, { useState } from 'react';
import { Activity, Wrench, Play } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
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

export default function ForecastImpactPanel({
  canPredict = false,
  onForecastDensity,
  onPredictImpact,
}) {
  const [densityForm, setDensityForm] = useState({
    track_section: 'SEC-NDLS-GZB-UP',
    start_hour: 6,
    horizon_hours: 8,
    day_of_week: 2,
    initial_lag_1: 3,
  });
  const [impactForm, setImpactForm] = useState({
    track_section_id: 'SEC-NDLS-GZB-UP',
    start_hour: 8,
    duration_minutes: 180,
    scheduled_trains_in_window: 4,
    high_priority_trains_in_window: 2,
    existing_blocks_overlap: 0,
  });
  const [densityRes, setDensityRes] = useState(null);
  const [impactRes, setImpactRes] = useState(null);
  const [busy, setBusy] = useState(false);
  const [errMsg, setErrMsg] = useState(null);

  const handleDensity = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrMsg(null);
    try {
      const res = await onForecastDensity({
        ...densityForm,
        start_hour: Number(densityForm.start_hour),
        horizon_hours: Number(densityForm.horizon_hours),
        day_of_week: Number(densityForm.day_of_week),
        initial_lag_1: Number(densityForm.initial_lag_1),
      });
      setDensityRes(res);
    } catch (err) {
      setErrMsg(err.message || 'Density forecast failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleImpact = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrMsg(null);
    try {
      const res = await onPredictImpact({
        ...impactForm,
        start_hour: Number(impactForm.start_hour),
        duration_minutes: Number(impactForm.duration_minutes),
        scheduled_trains_in_window: Number(impactForm.scheduled_trains_in_window),
        high_priority_trains_in_window: Number(impactForm.high_priority_trains_in_window),
        existing_blocks_overlap: Number(impactForm.existing_blocks_overlap),
      });
      setImpactRes(res);
    } catch (err) {
      setErrMsg(err.message || 'Maintenance impact forecast failed.');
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
          title="Multi-Hour Corridor Traffic Density Forecast"
          subtitle="Autoregressive hourly movement volume predictions with empirical uncertainty intervals"
          icon={Activity}
          action={<Badge variant="sky" size="xs">SYNTHETIC EXPERIMENT</Badge>}
        >
          <form onSubmit={handleDensity} className="space-y-3 text-xs font-mono mb-4">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              <div className="sm:col-span-2">
                <label className="block text-slate-400 mb-1">Track Section</label>
                <select
                  value={densityForm.track_section}
                  onChange={(e) => setDensityForm({ ...densityForm, track_section: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                >
                  {TRACK_SECTIONS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Start Hr</label>
                <input
                  type="number"
                  min="0"
                  max="23"
                  value={densityForm.start_hour}
                  onChange={(e) => setDensityForm({ ...densityForm, start_hour: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Horizon (h)</label>
                <input
                  type="number"
                  min="2"
                  max="24"
                  value={densityForm.horizon_hours}
                  onChange={(e) => setDensityForm({ ...densityForm, horizon_hours: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
            </div>
            <Button type="submit" variant="primary" size="sm" icon={Play} disabled={!canPredict || busy}>
              Forecast Traffic Density
            </Button>
          </form>

          {densityRes?.horizon?.length > 0 && (
            <div className="space-y-3">
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={densityRes.horizon}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="hour_label" stroke="#94a3b8" tick={{ fontSize: 10 }} />
                    <YAxis stroke="#94a3b8" tick={{ fontSize: 10 }} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '11px' }}
                    />
                    <Bar dataKey="predicted_movements" name="Predicted Movements/hr" fill="#38bdf8" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="upper_bound" name="80% Upper Bound" fill="#f59e0b" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="flex flex-wrap gap-1.5 text-[10px] font-mono">
                {densityRes.horizon.map((h) => (
                  <span key={h.hour_label} className="px-2 py-1 rounded bg-railway-darkest border border-railway-border text-slate-300">
                    {h.hour_label}: <strong className="text-sky-300">{h.predicted_movements}</strong> ({h.congestion_band})
                  </span>
                ))}
              </div>
            </div>
          )}
        </Card>

        <Card
          title="Maintenance Block Operational Impact Estimator"
          subtitle="ML cumulative knock-on delay forecast vs Phase 3 deterministic heuristics"
          icon={Wrench}
          action={<Badge variant="sky" size="xs">SYNTHETIC EXPERIMENT</Badge>}
        >
          <form onSubmit={handleImpact} className="space-y-3 text-xs font-mono mb-4">
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              <div className="sm:col-span-2">
                <label className="block text-slate-400 mb-1">Track Section</label>
                <select
                  value={impactForm.track_section_id}
                  onChange={(e) => setImpactForm({ ...impactForm, track_section_id: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                >
                  {TRACK_SECTIONS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Start Hour</label>
                <input
                  type="number"
                  min="0"
                  max="23"
                  value={impactForm.start_hour}
                  onChange={(e) => setImpactForm({ ...impactForm, start_hour: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Duration (min)</label>
                <input
                  type="number"
                  min="30"
                  max="720"
                  value={impactForm.duration_minutes}
                  onChange={(e) => setImpactForm({ ...impactForm, duration_minutes: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Scheduled Trains</label>
                <input
                  type="number"
                  min="0"
                  max="30"
                  value={impactForm.scheduled_trains_in_window}
                  onChange={(e) => setImpactForm({ ...impactForm, scheduled_trains_in_window: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">High Priority Trains</label>
                <input
                  type="number"
                  min="0"
                  max="20"
                  value={impactForm.high_priority_trains_in_window}
                  onChange={(e) => setImpactForm({ ...impactForm, high_priority_trains_in_window: e.target.value })}
                  className="w-full bg-railway-darkest border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
            </div>
            <Button type="submit" variant="primary" size="sm" icon={Play} disabled={!canPredict || busy}>
              Estimate Block Impact
            </Button>
          </form>

          {impactRes && (
            <div className="space-y-3 text-xs font-mono">
              <div className="p-3 rounded bg-railway-darkest border border-railway-border">
                <div className="text-slate-400 text-[10px]">PREDICTED CUMULATIVE DELAY</div>
                <div className="text-2xl font-bold text-amber-300 mt-0.5">
                  {impactRes.predicted_cumulative_delay_minutes} min
                </div>
                <div className="text-slate-400 text-[11px] mt-1">
                  80% Interval: [{impactRes.uncertainty?.lower_bound}, {impactRes.uncertainty?.upper_bound}] min
                </div>
              </div>
              <div className="space-y-1">
                {(impactRes.explanation || []).slice(0, 4).map((d) => (
                  <div key={d.feature} className="flex justify-between bg-railway-darkest px-2 py-1 rounded border border-railway-border/60">
                    <span className="text-slate-300">{d.feature} = {String(d.input_value)}</span>
                    <span className="text-sky-300">{d.local_effect > 0 ? '+' : ''}{d.local_effect}m</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
