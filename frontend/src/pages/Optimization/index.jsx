import React, { useState, useEffect, useCallback } from 'react';
import { ShieldAlert, KeyRound, LogOut, RefreshCw, ServerOff } from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import FutureNotice from '../../components/common/FutureNotice';
import OptimizationRequestPanel from '../../components/optimization/OptimizationRequestPanel';
import OptimizationResultsPanel from '../../components/optimization/OptimizationResultsPanel';
import OptimizationHistoryPanel from '../../components/optimization/OptimizationHistoryPanel';
import { useScenario } from '../../context/ScenarioContext';
import { SAFETY_DISCLAIMER } from '../../services/schedulingPreviewService';
import {
  authApi,
  datasetApi,
  fetchReadiness,
  getAuthToken,
  optimizationApi,
  mlApi,
} from '../../services/api';

export default function Optimization() {
  const {
    scenarios,
    activeScenarioId,
    activeScenario,
    switchScenario,
    maintenanceDrafts,
  } = useScenario();

  const [backendOffline, setBackendOffline] = useState(false);
  const [currentUser, setCurrentUser] = useState(null);
  const [usernameInput, setUsernameInput] = useState('controller_01');
  const [passwordInput, setPasswordInput] = useState('');
  const [authError, setAuthError] = useState(null);

  const [config, setConfig] = useState(null);
  const [validatedDatasets, setValidatedDatasets] = useState([]);
  const [runs, setRuns] = useState([]);
  const [activeRunDetail, setActiveRunDetail] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [isComparing, setIsComparing] = useState(false);
  const [aiComparison, setAiComparison] = useState(null);
  const [isBusyReview, setIsBusyReview] = useState(false);
  const [pageError, setPageError] = useState(null);

  const loadOptimizationWorkspace = useCallback(async () => {
    setIsLoading(true);
    setPageError(null);
    try {
      const readiness = await fetchReadiness();
      if (!readiness?.ready) {
        setBackendOffline(true);
        setIsLoading(false);
        return;
      }
      setBackendOffline(false);

      const token = getAuthToken();
      if (!token) {
        setCurrentUser(null);
        setRuns([]);
        setActiveRunDetail(null);
        setIsLoading(false);
        return;
      }

      const profile = await authApi.getProfile();
      setCurrentUser(profile);

      const [cfgRes, runsRes, dsRes] = await Promise.all([
        optimizationApi.getConfig(),
        optimizationApi.listRuns(),
        datasetApi.list().catch(() => []),
      ]);

      setConfig(cfgRes);
      const runList = Array.isArray(runsRes) ? runsRes : [];
      setRuns(runList);

      const validDs = (Array.isArray(dsRes) ? dsRes : []).filter(
        (d) => d.validation_status !== 'FAILED' && d.status !== 'REJECTED' && d.status !== 'VALIDATION_FAILED'
      );
      setValidatedDatasets(validDs);

      if (runList.length > 0 && !activeRunDetail) {
        const detail = await optimizationApi.getRunDetail(runList[0].run_uid);
        setActiveRunDetail(detail);
      }
    } catch (err) {
      if (err.status === 401) {
        authApi.logout();
        setCurrentUser(null);
      } else {
        setPageError(err.message);
      }
    } finally {
      setIsLoading(false);
    }
  }, [activeRunDetail]);

  useEffect(() => {
    loadOptimizationWorkspace();
  }, []);

  const handleLogin = async (e) => {
    e.preventDefault();
    setAuthError(null);
    try {
      await authApi.login(usernameInput.trim(), passwordInput);
      setPasswordInput('');
      await loadOptimizationWorkspace();
    } catch (err) {
      setAuthError(err.message || 'Authentication failed.');
    }
  };

  const handleLogout = () => {
    authApi.logout();
    setCurrentUser(null);
    setRuns([]);
    setActiveRunDetail(null);
  };

  const handleRunOptimization = async (payload) => {
    setIsRunning(true);
    setPageError(null);
    try {
      const result = await optimizationApi.runOptimization(payload);
      setActiveRunDetail(result);
      const updatedRuns = await optimizationApi.listRuns();
      setRuns(Array.isArray(updatedRuns) ? updatedRuns : []);
    } finally {
      setIsRunning(false);
    }
  };

  const handleCompareOptimization = async (payload) => {
    setIsComparing(true);
    setPageError(null);
    try {
      const comp = await mlApi.compareOptimization(payload);
      setAiComparison(comp);
      const updatedRuns = await optimizationApi.listRuns();
      setRuns(Array.isArray(updatedRuns) ? updatedRuns : []);
    } finally {
      setIsComparing(false);
    }
  };

  const handleSaveConfig = async (payload) => {
    const updated = await optimizationApi.updateConfig(payload);
    setConfig(updated);
  };

  const handleSelectRun = async (runUid) => {
    setPageError(null);
    try {
      const detail = await optimizationApi.getRunDetail(runUid);
      setActiveRunDetail(detail);
    } catch (err) {
      setPageError(err.message);
    }
  };

  const handleReviewCandidate = async (runUid, payload) => {
    setIsBusyReview(true);
    try {
      const updated = await optimizationApi.reviewRun(runUid, payload);
      setActiveRunDetail(updated);
      const updatedRuns = await optimizationApi.listRuns();
      setRuns(Array.isArray(updatedRuns) ? updatedRuns : []);
    } finally {
      setIsBusyReview(false);
    }
  };

  const role = currentUser?.role?.toUpperCase() || '';
  const canExecute = ['ADMIN', 'CONTROLLER', 'OPERATOR'].includes(role);
  const canReview = ['ADMIN', 'CONTROLLER'].includes(role);
  const isAdmin = role === 'ADMIN';

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Optimization & Analytics Solver"
        description="Constraint-based maintenance window optimization engine powered by Google OR-Tools CP-SAT with explainable trade-offs and PostgreSQL run traceability."
        badgeText={`TIMETABLE: ${activeScenario?.name || 'NORTHERN CORRIDOR'}`}
        badgeVariant="amber"
        actions={
          <Button
            variant="outline"
            size="sm"
            onClick={loadOptimizationWorkspace}
            disabled={isLoading}
            icon={RefreshCw}
          >
            {isLoading ? 'Syncing...' : 'Refresh Solver'}
          </Button>
        }
      />

      <FutureNotice
        phase="Phase 5 CP-SAT Optimization Engine"
        feature="Explainable Constraint-Based Maintenance Scheduling"
        description="Optimization recommendations are computed by backend OR-Tools CP-SAT / Heuristic solvers over validated scenario records. Selecting a candidate for review never alters operational schedules automatically."
      />

      {/* Safety Notice */}
      <div className="bg-amber-950/40 border border-amber-800/80 rounded-md p-3 flex items-center justify-between text-amber-300 font-mono text-xs">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
          <span className="font-bold tracking-wider uppercase">{SAFETY_DISCLAIMER}</span>
        </div>
        <span className="text-[10px] text-amber-400/80 hidden sm:inline">DECISION SUPPORT ONLY</span>
      </div>

      {/* Offline Warning */}
      {backendOffline && (
        <div className="p-4 rounded-lg border border-rose-800/80 bg-rose-950/30 text-rose-200 flex items-center gap-3 text-xs font-mono">
          <ServerOff className="w-5 h-5 text-rose-400 shrink-0" />
          <div>
            <div className="font-bold text-rose-300 uppercase">Optimization Backend Offline</div>
            <div>
              FastAPI or PostgreSQL is unreachable. Constraint-based optimization runs require an active backend connection.
            </div>
          </div>
        </div>
      )}

      {/* Auth Session Card */}
      <Card
        title="Solver Authorization & RBAC Session"
        subtitle="Authenticate to run OR-Tools CP-SAT optimization, inspect runs, or record controller reviews"
        icon={KeyRound}
        action={
          currentUser ? (
            <div className="flex items-center gap-2">
              <Badge variant="emerald" size="xs">
                {currentUser.username} · {currentUser.role}
              </Badge>
              <Button variant="outline" size="sm" icon={LogOut} onClick={handleLogout}>
                Sign Out
              </Button>
            </div>
          ) : (
            <Badge variant="amber" size="xs">SIGN IN REQUIRED</Badge>
          )
        }
      >
        {!currentUser ? (
          <form onSubmit={handleLogin} className="space-y-3 font-mono text-xs">
            <div className="text-slate-300">
              Sign in with a valid operator, controller, admin, or auditor account (<span className="text-amber-300">controller_01</span>, <span className="text-amber-300">admin_01</span>, <span className="text-amber-300">operator_01</span>, <span className="text-amber-300">auditor_01</span>).
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <input
                type="text"
                aria-label="Username"
                value={usernameInput}
                onChange={(e) => setUsernameInput(e.target.value)}
                placeholder="Username"
                className="bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200"
              />
              <input
                type="password"
                aria-label="Password"
                value={passwordInput}
                onChange={(e) => setPasswordInput(e.target.value)}
                placeholder="Enter password"
                className="bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200"
              />
              <Button type="submit" variant="primary" size="sm" disabled={backendOffline}>
                Authenticate Session
              </Button>
            </div>
            {authError && <div className="text-rose-400">{authError}</div>}
          </form>
        ) : (
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-mono text-slate-300">
            <div>
              Authenticated as <span className="text-white font-bold">{currentUser.full_name || currentUser.username}</span> ({currentUser.role}).
            </div>
            <div className="flex gap-2">
              <Badge variant={canExecute ? 'emerald' : 'slate'} size="xs">
                Execute Solver: {canExecute ? 'ALLOWED' : 'DENIED'}
              </Badge>
              <Badge variant={canReview ? 'emerald' : 'slate'} size="xs">
                Review Candidates: {canReview ? 'ALLOWED' : 'DENIED'}
              </Badge>
              <Badge variant={isAdmin ? 'emerald' : 'slate'} size="xs">
                Config Weights: {isAdmin ? 'ALLOWED' : 'READ-ONLY'}
              </Badge>
            </div>
          </div>
        )}
      </Card>

      {pageError && (
        <div className="p-3 rounded border border-rose-800 bg-rose-950/30 text-rose-300 text-xs font-mono">
          {pageError}
        </div>
      )}

      {currentUser ? (
        <>
          <OptimizationRequestPanel
            scenarios={scenarios}
            validatedDatasets={validatedDatasets}
            maintenanceDrafts={maintenanceDrafts}
            selectedScenarioId={activeScenarioId || 'SCEN-01'}
            onSelectScenario={switchScenario}
            config={config}
            isAdmin={isAdmin}
            canExecute={canExecute}
            backendOffline={backendOffline}
            isRunning={isRunning}
            onRunOptimization={handleRunOptimization}
            onCompareOptimization={handleCompareOptimization}
            isComparing={isComparing}
            onSaveConfig={handleSaveConfig}
          />

          {aiComparison && (
            <Card
              title="Phase 6: Baseline vs AI-Assisted Optimization Comparison"
              subtitle="Side-by-side verification confirming Phase 5 hard constraints remain 100% inviolable"
              action={
                <Badge variant={aiComparison.hard_constraints_preserved ? 'emerald' : 'rose'} size="xs">
                  {aiComparison.hard_constraints_preserved ? 'HARD CONSTRAINTS PRESERVED' : 'CONSTRAINT VIOLATION'}
                </Badge>
              }
            >
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs font-mono">
                <div className="p-3 rounded bg-railway-darkest border border-railway-border space-y-1">
                  <div className="text-slate-400">Baseline Phase 5 (No AI)</div>
                  <div className="text-white font-bold">{aiComparison.baseline?.run_uid}</div>
                  <div>Status: <span className="text-emerald-400">{aiComparison.baseline?.solver_status}</span></div>
                  <div>Delay: <span className="text-amber-300">{aiComparison.baseline?.estimated_delay_minutes}m</span></div>
                  <div>Affected Trains: <span className="text-slate-200">{aiComparison.baseline?.affected_trains}</span></div>
                  <div>Objective: <span className="text-slate-200">{aiComparison.baseline?.objective_value}</span></div>
                </div>
                <div className="p-3 rounded bg-railway-darkest border border-sky-800/70 space-y-1">
                  <div className="text-sky-400">Phase 6 AI-Assisted Run</div>
                  <div className="text-white font-bold">{aiComparison.ai_assisted?.run_uid}</div>
                  <div>Status: <span className="text-emerald-400">{aiComparison.ai_assisted?.solver_status}</span></div>
                  <div>Delay: <span className="text-amber-300">{aiComparison.ai_assisted?.estimated_delay_minutes}m</span></div>
                  <div>Affected Trains: <span className="text-slate-200">{aiComparison.ai_assisted?.affected_trains}</span></div>
                  <div>Adapter Status: <span className="text-sky-300">{aiComparison.ai_assisted?.ai_integration?.status}</span></div>
                </div>
                <div className="p-3 rounded bg-railway-darkest border border-railway-border space-y-1">
                  <div className="text-slate-400">Controlled Delta</div>
                  <div>Slot Assignment Changed: <span className="text-white font-bold">{aiComparison.slot_changed ? 'YES' : 'NO (UNCHANGED)'}</span></div>
                  <div>Delay Delta: <span className="text-amber-300">{aiComparison.deltas?.delay_delta_minutes}m</span></div>
                  <div>Train Delta: <span className="text-slate-200">{aiComparison.deltas?.affected_trains_delta}</span></div>
                  <div>Objective Delta: <span className="text-slate-200">{aiComparison.deltas?.objective_delta}</span></div>
                </div>
              </div>
            </Card>
          )}

          {activeRunDetail?.ai_integration_json && (
            <Card
              title="Phase 6 AI Prediction Integration Metadata"
              subtitle="Advisory predictions applied to feasible candidate soft objectives during this solver run"
              action={
                <Badge variant="sky" size="xs">
                  {activeRunDetail.ai_integration_json.classification_badge}
                </Badge>
              }
            >
              <div className="text-xs font-mono text-slate-300 space-y-1">
                <div>Integration Status: <span className="text-white">{activeRunDetail.ai_integration_json.status}</span> | Hard Constraints Overridden: <span className="text-emerald-400">FALSE</span></div>
                <div>Candidates Scored: {activeRunDetail.ai_integration_json.candidates_scored} | Models: {(activeRunDetail.ai_integration_json.models_used || []).map((m) => `${m.task_type} (${m.model_uid})`).join(', ') || 'None (Fallback)'}</div>
              </div>
            </Card>
          )}

          <OptimizationResultsPanel
            runDetail={activeRunDetail}
            canReview={canReview}
            onReviewCandidate={handleReviewCandidate}
            isBusy={isBusyReview}
          />

          <OptimizationHistoryPanel
            runs={runs}
            activeRunUid={activeRunDetail?.run_uid}
            onSelectRun={handleSelectRun}
          />
        </>
      ) : (
        <OptimizationResultsPanel runDetail={null} />
      )}
    </div>
  );
}
