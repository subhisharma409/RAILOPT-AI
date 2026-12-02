import React, { useState } from 'react';
import { Play, Plus, Trash2, Sliders, Save, AlertTriangle } from 'lucide-react';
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

export default function OptimizationRequestPanel({
  scenarios = [],
  validatedDatasets = [],
  maintenanceDrafts = [],
  selectedScenarioId,
  onSelectScenario,
  config,
  isAdmin = false,
  canExecute = false,
  backendOffline = false,
  isRunning = false,
  onRunOptimization,
  onCompareOptimization,
  isComparing = false,
  onSaveConfig,
}) {
  const [datasetUid, setDatasetUid] = useState('');
  const [solverType, setSolverType] = useState('OR_TOOLS_CP_SAT');
  const [horizonStart, setHorizonStart] = useState('00:00');
  const [horizonEnd, setHorizonEnd] = useState('23:59');
  const [avoidHighPriority, setAvoidHighPriority] = useState(false);
  const [allowUnscheduled, setAllowUnscheduled] = useState(false);
  const [useAiPredictions, setUseAiPredictions] = useState(false);

  const [tasks, setTasks] = useState(() => {
    const first = maintenanceDrafts?.[0];
    return [
      {
        task_code: first?.block_code || 'BLK-OPT-01',
        title: first?.title || 'GZB Track Tamping & Alignment',
        track_section_id: first?.track_section_id || 'SEC-NDLS-GZB-UP',
        requested_start_time: first?.start_time || '06:00',
        duration_minutes: Number(first?.requested_duration_minutes) || 180,
        priority: first?.priority || 'High',
      },
    ];
  });

  const [weights, setWeights] = useState({
    w1_train_delay: config?.w1_train_delay ?? 3.0,
    w2_affected_trains: config?.w2_affected_trains ?? 2.0,
    w3_maintenance_conflict: config?.w3_maintenance_conflict ?? 4.0,
    w4_requested_time_deviation: config?.w4_requested_time_deviation ?? 1.0,
    w5_priority_penalty: config?.w5_priority_penalty ?? 1.5,
    w6_schedule_change: config?.w6_schedule_change ?? 0.5,
  });

  const [timeLimitSeconds, setTimeLimitSeconds] = useState(config?.time_limit_seconds ?? 5.0);
  const [granularityMinutes, setGranularityMinutes] = useState(config?.granularity_minutes ?? 30);
  const [formError, setFormError] = useState(null);
  const [configMsg, setConfigMsg] = useState(null);

  const handleTaskChange = (idx, field, val) => {
    setTasks((prev) =>
      prev.map((t, i) => (i === idx ? { ...t, [field]: val } : t))
    );
  };

  const handleAddTask = () => {
    if (tasks.length >= 10) return;
    const nextNum = tasks.length + 1;
    setTasks((prev) => [
      ...prev,
      {
        task_code: `BLK-OPT-0${nextNum}`,
        title: `Corridor Maintenance Task ${nextNum}`,
        track_section_id: TRACK_SECTIONS[nextNum % TRACK_SECTIONS.length],
        requested_start_time: '02:00',
        duration_minutes: 120,
        priority: 'Medium',
      },
    ]);
  };

  const handleRemoveTask = (idx) => {
    if (tasks.length <= 1) return;
    setTasks((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleLoadDraftIntoTask = (idx, blockCode) => {
    const found = maintenanceDrafts.find((d) => (d.block_code || d.id) === blockCode);
    if (!found) return;
    setTasks((prev) =>
      prev.map((t, i) =>
        i === idx
          ? {
              task_code: found.block_code || `BLK-${i + 1}`,
              title: found.title,
              track_section_id: found.track_section_id,
              requested_start_time: found.start_time,
              duration_minutes: Number(found.requested_duration_minutes) || 180,
              priority: found.priority || 'High',
            }
          : t
      )
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    const codes = tasks.map((t) => t.task_code.trim());
    if (new Set(codes).size !== codes.length) {
      setFormError('Each maintenance task in the optimization request must have a unique task_code.');
      return;
    }

    try {
      await onRunOptimization({
        scenario_id: selectedScenarioId,
        dataset_uid: datasetUid || null,
        solver_type: solverType,
        tasks: tasks.map((t) => ({
          ...t,
          task_code: t.task_code.trim(),
          title: t.title.trim(),
          duration_minutes: Number(t.duration_minutes),
        })),
        horizon_start_time: horizonStart,
        horizon_end_time: horizonEnd,
        avoid_high_priority_trains: avoidHighPriority,
        allow_unscheduled: allowUnscheduled,
        use_ai_predictions: useAiPredictions,
        ai_delay_weight: 0.5,
        ai_risk_weight: 0.5,
        weights: {
          w1_train_delay: Number(weights.w1_train_delay),
          w2_affected_trains: Number(weights.w2_affected_trains),
          w3_maintenance_conflict: Number(weights.w3_maintenance_conflict),
          w4_requested_time_deviation: Number(weights.w4_requested_time_deviation),
          w5_priority_penalty: Number(weights.w5_priority_penalty),
          w6_schedule_change: Number(weights.w6_schedule_change),
        },
        limits: {
          time_limit_seconds: Number(timeLimitSeconds),
          granularity_minutes: Number(granularityMinutes),
          max_candidates_per_task: 24,
          max_tasks_per_request: 10,
          num_search_workers: 1,
          random_seed: 42,
        },
      });
    } catch (err) {
      setFormError(err.message || 'Optimization execution failed.');
    }
  };

  const handleSaveDefaults = async () => {
    setFormError(null);
    setConfigMsg(null);
    try {
      await onSaveConfig({
        ...weights,
        time_limit_seconds: Number(timeLimitSeconds),
        granularity_minutes: Number(granularityMinutes),
      });
      setConfigMsg('Global optimization weights & limits saved to PostgreSQL.');
    } catch (err) {
      setFormError(err.message);
    }
  };

  return (
    <Card
      title="Constraint-Based Optimization Request Configuration"
      subtitle="Configure target scenario, multi-task maintenance blocks, operational restrictions, and objective weights"
      icon={Sliders}
      action={<Badge variant="amber" size="xs">{solverType}</Badge>}
    >
      <form onSubmit={handleSubmit} className="space-y-5 font-mono text-xs">
        {formError && (
          <div className="p-3 rounded border border-rose-800/80 bg-rose-950/30 text-rose-300 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{formError}</span>
          </div>
        )}
        {configMsg && (
          <div className="p-3 rounded border border-emerald-800/80 bg-emerald-950/30 text-emerald-300">
            {configMsg}
          </div>
        )}

        {/* Top Configuration Row */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div>
            <label className="block text-slate-400 mb-1">Timetable Scenario *</label>
            <select
              aria-label="Optimization Scenario"
              value={selectedScenarioId}
              onChange={(e) => onSelectScenario(e.target.value)}
              className="w-full bg-railway-darkest border border-railway-border rounded px-2.5 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
            >
              {scenarios.map((s) => (
                <option key={s.id} value={s.scenario_id || s.id}>
                  {s.name} ({s.trains?.length || s.train_count || 0} trains)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-slate-400 mb-1">Solver Engine</label>
            <select
              aria-label="Solver Engine"
              value={solverType}
              onChange={(e) => setSolverType(e.target.value)}
              className="w-full bg-railway-darkest border border-railway-border rounded px-2.5 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
            >
              <option value="OR_TOOLS_CP_SAT">Google OR-Tools CP-SAT</option>
              <option value="DETERMINISTIC_HEURISTIC">Deterministic Heuristic Baseline</option>
            </select>
          </div>

          <div>
            <label className="block text-slate-400 mb-1">Validated Dataset Provenance</label>
            <select
              aria-label="Validated Dataset Provenance"
              value={datasetUid}
              onChange={(e) => setDatasetUid(e.target.value)}
              className="w-full bg-railway-darkest border border-railway-border rounded px-2.5 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
            >
              <option value="">Baseline Scenario Data</option>
              {validatedDatasets.map((ds) => (
                <option key={ds.dataset_uid} value={ds.dataset_uid}>
                  {ds.name} ({ds.validation_status})
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-slate-400 mb-1">Horizon Start</label>
              <input
                type="text"
                aria-label="Horizon Start"
                value={horizonStart}
                onChange={(e) => setHorizonStart(e.target.value)}
                className="w-full bg-railway-darkest border border-railway-border rounded px-2.5 py-2 text-slate-200"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Horizon End</label>
              <input
                type="text"
                aria-label="Horizon End"
                value={horizonEnd}
                onChange={(e) => setHorizonEnd(e.target.value)}
                className="w-full bg-railway-darkest border border-railway-border rounded px-2.5 py-2 text-slate-200"
              />
            </div>
          </div>
        </div>

        {/* Maintenance Tasks List */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-slate-200 font-semibold uppercase tracking-wider text-[11px]">
              Maintenance Tasks ({tasks.length} / 10 max)
            </span>
            <Button
              type="button"
              variant="outline"
              size="sm"
              icon={Plus}
              onClick={handleAddTask}
              disabled={tasks.length >= 10}
            >
              Add Maintenance Task
            </Button>
          </div>

          {tasks.map((task, idx) => (
            <div
              key={idx}
              className="p-3 rounded bg-railway-darkest border border-railway-border grid grid-cols-1 md:grid-cols-7 gap-2.5 items-end"
            >
              <div>
                <label className="block text-[10px] text-slate-400 mb-1">Task Code *</label>
                <input
                  type="text"
                  value={task.task_code}
                  onChange={(e) => handleTaskChange(idx, 'task_code', e.target.value)}
                  className="w-full bg-railway-surface border border-railway-border rounded px-2 py-1.5 text-amber-300"
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-[10px] text-slate-400 mb-1">Title / Prefill Draft</label>
                <div className="flex gap-1">
                  <input
                    type="text"
                    value={task.title}
                    onChange={(e) => handleTaskChange(idx, 'title', e.target.value)}
                    className="w-full bg-railway-surface border border-railway-border rounded px-2 py-1.5 text-slate-200"
                  />
                  {maintenanceDrafts.length > 0 && (
                    <select
                      aria-label={`Prefill Draft ${idx}`}
                      value=""
                      onChange={(e) => handleLoadDraftIntoTask(idx, e.target.value)}
                      className="w-24 bg-railway-surface border border-railway-border rounded px-1 py-1.5 text-slate-400 text-[10px]"
                    >
                      <option value="">Draft...</option>
                      {maintenanceDrafts.map((d) => (
                        <option key={d.block_code || d.id} value={d.block_code || d.id}>
                          {d.block_code || d.title}
                        </option>
                      ))}
                    </select>
                  )}
                </div>
              </div>
              <div>
                <label className="block text-[10px] text-slate-400 mb-1">Track Section</label>
                <select
                  value={task.track_section_id}
                  onChange={(e) => handleTaskChange(idx, 'track_section_id', e.target.value)}
                  className="w-full bg-railway-surface border border-railway-border rounded px-2 py-1.5 text-slate-200"
                >
                  {TRACK_SECTIONS.map((sec) => (
                    <option key={sec} value={sec}>{sec}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[10px] text-slate-400 mb-1">Requested Start</label>
                <input
                  type="text"
                  value={task.requested_start_time}
                  onChange={(e) => handleTaskChange(idx, 'requested_start_time', e.target.value)}
                  className="w-full bg-railway-surface border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-[10px] text-slate-400 mb-1">Duration (m) / Priority</label>
                <div className="flex gap-1">
                  <input
                    type="number"
                    min="15"
                    max="720"
                    value={task.duration_minutes}
                    onChange={(e) => handleTaskChange(idx, 'duration_minutes', e.target.value)}
                    className="w-16 bg-railway-surface border border-railway-border rounded px-2 py-1.5 text-slate-200"
                  />
                  <select
                    value={task.priority}
                    onChange={(e) => handleTaskChange(idx, 'priority', e.target.value)}
                    className="w-full bg-railway-surface border border-railway-border rounded px-1.5 py-1.5 text-slate-200"
                  >
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                  </select>
                </div>
              </div>
              <div className="flex justify-end">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  icon={Trash2}
                  disabled={tasks.length <= 1}
                  onClick={() => handleRemoveTask(idx)}
                  aria-label={`Remove Task ${idx}`}
                >
                  Remove
                </Button>
              </div>
            </div>
          ))}
        </div>

        {/* Operational Restrictions & Objective Weights */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 pt-1">
          <div className="p-3 rounded bg-railway-darkest border border-railway-border space-y-2.5">
            <div className="text-slate-200 font-semibold text-[11px] uppercase">
              Operational Restrictions & Solver Bounds
            </div>
            <label className="flex items-center gap-2 text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={avoidHighPriority}
                onChange={(e) => setAvoidHighPriority(e.target.checked)}
                className="accent-amber-500"
              />
              <span>Hard Constraint: Reject overlaps with High-Priority Express trains</span>
            </label>
            <label className="flex items-center gap-2 text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={allowUnscheduled}
                onChange={(e) => setAllowUnscheduled(e.target.checked)}
                className="accent-amber-500"
              />
              <span>Allow optional tasks to remain unscheduled (with priority penalty)</span>
            </label>
            <label className="flex items-center gap-2 text-sky-300 cursor-pointer">
              <input
                type="checkbox"
                checked={useAiPredictions}
                onChange={(e) => setUseAiPredictions(e.target.checked)}
                className="accent-sky-400"
              />
              <span>Enable Phase 6 AI Prediction Inputs (Advisory Soft Penalty Only)</span>
            </label>
            <div className="grid grid-cols-2 gap-3 pt-1">
              <div>
                <label className="block text-[10px] text-slate-400 mb-1">Time Limit (sec, 0.5-30)</label>
                <input
                  type="number"
                  step="0.5"
                  min="0.5"
                  max="30"
                  value={timeLimitSeconds}
                  onChange={(e) => setTimeLimitSeconds(e.target.value)}
                  className="w-full bg-railway-surface border border-railway-border rounded px-2 py-1.5 text-slate-200"
                />
              </div>
              <div>
                <label className="block text-[10px] text-slate-400 mb-1">Slot Granularity (min)</label>
                <select
                  value={granularityMinutes}
                  onChange={(e) => setGranularityMinutes(Number(e.target.value))}
                  className="w-full bg-railway-surface border border-railway-border rounded px-2 py-1.5 text-slate-200"
                >
                  <option value={30}>30 minutes</option>
                  <option value={60}>60 minutes</option>
                  <option value={120}>120 minutes</option>
                </select>
              </div>
            </div>
          </div>

          <div className="p-3 rounded bg-railway-darkest border border-railway-border space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-slate-200 font-semibold text-[11px] uppercase">
                Normalized Multi-Objective Weights (0.0 – 10.0)
              </span>
              {isAdmin && (
                <Button type="button" variant="outline" size="sm" icon={Save} onClick={handleSaveDefaults}>
                  Save Defaults (ADMIN)
                </Button>
              )}
            </div>
            <div className="grid grid-cols-3 gap-2 text-[11px]">
              {[
                ['w1_train_delay', 'W1 Delay'],
                ['w2_affected_trains', 'W2 Trains'],
                ['w3_maintenance_conflict', 'W3 Maint Overlap'],
                ['w4_requested_time_deviation', 'W4 Time Shift'],
                ['w5_priority_penalty', 'W5 Priority'],
                ['w6_schedule_change', 'W6 Sched Change'],
              ].map(([key, label]) => (
                <div key={key}>
                  <label className="block text-slate-400 mb-0.5">{label}</label>
                  <input
                    type="number"
                    step="0.5"
                    min="0"
                    max="10"
                    value={weights[key]}
                    onChange={(e) => setWeights({ ...weights, [key]: e.target.value })}
                    className="w-full bg-railway-surface border border-railway-border rounded px-2 py-1 text-slate-200"
                  />
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap justify-end gap-2 pt-1">
          {onCompareOptimization && (
            <Button
              type="button"
              variant="outline"
              size="md"
              disabled={!canExecute || backendOffline || isRunning || isComparing}
              onClick={async () => {
                setFormError(null);
                try {
                  await onCompareOptimization({
                    scenario_id: selectedScenarioId,
                    dataset_uid: datasetUid || null,
                    solver_type: solverType,
                    tasks: tasks.map((t) => ({
                      ...t,
                      task_code: t.task_code.trim(),
                      title: t.title.trim(),
                      duration_minutes: Number(t.duration_minutes),
                    })),
                    horizon_start_time: horizonStart,
                    horizon_end_time: horizonEnd,
                    avoid_high_priority_trains: avoidHighPriority,
                    allow_unscheduled: allowUnscheduled,
                    weights: {
                      w1_train_delay: Number(weights.w1_train_delay),
                      w2_affected_trains: Number(weights.w2_affected_trains),
                      w3_maintenance_conflict: Number(weights.w3_maintenance_conflict),
                      w4_requested_time_deviation: Number(weights.w4_requested_time_deviation),
                      w5_priority_penalty: Number(weights.w5_priority_penalty),
                      w6_schedule_change: Number(weights.w6_schedule_change),
                    },
                    limits: {
                      time_limit_seconds: Number(timeLimitSeconds),
                      granularity_minutes: Number(granularityMinutes),
                      max_candidates_per_task: 24,
                      max_tasks_per_request: 10,
                      num_search_workers: 1,
                      random_seed: 42,
                    },
                  });
                } catch (err) {
                  setFormError(err.message || 'AI comparison failed.');
                }
              }}
            >
              {isComparing ? 'Comparing Baseline vs AI...' : 'Compare Baseline vs AI-Assisted'}
            </Button>
          )}
          <Button
            type="submit"
            variant="primary"
            size="md"
            icon={Play}
            disabled={!canExecute || backendOffline || isRunning}
          >
            {isRunning ? 'Executing Solver...' : 'Run Constraint Optimization'}
          </Button>
        </div>
      </form>
    </Card>
  );
}
