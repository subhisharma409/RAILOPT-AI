import React, { useState, useEffect, useCallback } from 'react';
import {
  BrainCircuit,
  ShieldAlert,
  KeyRound,
  LogOut,
  RefreshCw,
  ServerOff,
  CheckCircle2,
  Sparkles,
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import FutureNotice from '../../components/common/FutureNotice';
import DelayRiskPanel from '../../components/ml/DelayRiskPanel';
import ForecastImpactPanel from '../../components/ml/ForecastImpactPanel';
import AnomalyAndAssetPanel from '../../components/ml/AnomalyAndAssetPanel';
import RegistryMonitoringPanel from '../../components/ml/RegistryMonitoringPanel';
import { useScenario } from '../../context/ScenarioContext';
import { SAFETY_DISCLAIMER } from '../../services/schedulingPreviewService';
import { authApi, fetchReadiness, getAuthToken, mlApi } from '../../services/api';

const TABS = [
  { id: 'overview', label: 'Overview & Data Sufficiency' },
  { id: 'delay', label: 'Train Delay & Risk' },
  { id: 'forecast', label: 'Density & Block Impact' },
  { id: 'anomalies', label: 'Anomalies & Asset Heuristics' },
  { id: 'registry', label: 'Model Registry & Drift' },
];

export default function PredictiveIntelligence() {
  const { scenarios } = useScenario();
  const [activeTab, setActiveTab] = useState('overview');
  const [backendOffline, setBackendOffline] = useState(false);
  const [currentUser, setCurrentUser] = useState(null);
  const [usernameInput, setUsernameInput] = useState('admin_01');
  const [passwordInput, setPasswordInput] = useState('');
  const [authError, setAuthError] = useState(null);

  const [sufficiency, setSufficiency] = useState(null);
  const [models, setModels] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [indicators, setIndicators] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isTrainingAll, setIsTrainingAll] = useState(false);
  const [pageError, setPageError] = useState(null);

  const loadWorkspace = useCallback(async () => {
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
        setSufficiency(null);
        setModels([]);
        setIsLoading(false);
        return;
      }

      const profile = await authApi.getProfile();
      setCurrentUser(profile);

      const [sufRes, modRes, predRes, indRes] = await Promise.all([
        mlApi.getDataSufficiency(),
        mlApi.listModels(),
        mlApi.listPredictions({ limit: 25 }),
        mlApi.getPredictiveMaintenanceIndicators(),
      ]);
      setSufficiency(sufRes);
      setModels(Array.isArray(modRes) ? modRes : []);
      setPredictions(Array.isArray(predRes) ? predRes : []);
      setIndicators(indRes);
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
  }, []);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const handleLogin = async (e) => {
    e.preventDefault();
    setAuthError(null);
    try {
      await authApi.login(usernameInput.trim(), passwordInput);
      setPasswordInput('');
      await loadWorkspace();
    } catch (err) {
      setAuthError(err.message || 'Authentication failed.');
    }
  };

  const handleLogout = () => {
    authApi.logout();
    setCurrentUser(null);
    setModels([]);
    setSufficiency(null);
  };

  const role = currentUser?.role?.toUpperCase() || '';
  const isAdmin = role === 'ADMIN';
  const canPredict = ['ADMIN', 'CONTROLLER', 'OPERATOR'].includes(role);
  const canRecordOutcome = ['ADMIN', 'CONTROLLER'].includes(role);

  const activeModelsCount = models.filter((m) => m.status === 'ACTIVE').length;

  return (
    <div className="space-y-6 min-w-0 max-w-full overflow-x-hidden">
      <PageHeader
        title="Predictive Railway Intelligence & Operational Forecasting"
        description="Reproducible ML forecasting, anomaly detection, drift monitoring, and data-sufficiency governance connected to PostgreSQL and Phase 5 optimization."
        badgeText={activeModelsCount > 0 ? `${activeModelsCount} ACTIVE MODELS` : 'EXPERIMENTS READY'}
        badgeVariant={activeModelsCount > 0 ? 'emerald' : 'amber'}
        actions={
          <Button
            variant="outline"
            size="sm"
            onClick={loadWorkspace}
            disabled={isLoading}
            icon={RefreshCw}
          >
            {isLoading ? 'Syncing...' : 'Refresh ML Workspace'}
          </Button>
        }
      />

      <FutureNotice
        phase="Phase 6 Predictive ML Layer"
        feature="Historical Data Honesty & Synthetic Experiment Separation"
        description="PostgreSQL timetables currently hold scheduled times without historical actual-arrival or asset failure logs. All supervised ML pipelines run explicitly as reproducible SYNTHETIC-DATA-BASED EXPERIMENTS, and Predictive Maintenance emits HEURISTIC INDICATORS only."
      />

      <div className="bg-amber-950/40 border border-amber-800/80 rounded-md p-3 flex flex-wrap items-center justify-between gap-2 text-amber-300 font-mono text-xs">
        <div className="flex items-center gap-2 min-w-0">
          <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
          <span className="font-bold tracking-wider uppercase break-words">{SAFETY_DISCLAIMER}</span>
        </div>
        <span className="text-[10px] text-amber-400/80 hidden sm:inline">ADVISORY INTELLIGENCE ONLY</span>
      </div>

      {backendOffline && (
        <div className="p-4 rounded-md border border-rose-800/80 bg-rose-950/30 text-rose-300 flex items-center gap-3 text-xs font-mono">
          <ServerOff className="w-5 h-5 text-rose-400 shrink-0" />
          <div>
            <div className="font-bold">Backend API Offline or Unreachable</div>
            <div className="text-rose-400/80">ML training, inference, and drift monitoring require live FastAPI + PostgreSQL services.</div>
          </div>
        </div>
      )}

      {/* Session Auth Card */}
      <Card
        title="Predictive ML Session & Governance RBAC"
        subtitle="Model training & promotion require ADMIN; forecasting supports ADMIN / CONTROLLER / OPERATOR; AUDITOR is read-only"
        icon={KeyRound}
        action={
          currentUser ? (
            <div className="flex items-center gap-2">
              <Badge variant="emerald" size="xs">{currentUser.username} ({currentUser.role})</Badge>
              <Button variant="outline" size="sm" icon={LogOut} onClick={handleLogout}>Sign Out</Button>
            </div>
          ) : (
            <Badge variant="slate" size="xs">UNAUTHENTICATED</Badge>
          )
        }
      >
        {!currentUser ? (
          <form onSubmit={handleLogin} className="space-y-3 font-mono text-xs">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <input
                type="text"
                aria-label="ML Username"
                value={usernameInput}
                onChange={(e) => setUsernameInput(e.target.value)}
                placeholder="Username (e.g. admin_01)"
                className="bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200"
              />
              <input
                type="password"
                aria-label="ML Password"
                value={passwordInput}
                onChange={(e) => setPasswordInput(e.target.value)}
                placeholder="Enter password"
                className="bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200"
              />
              <Button type="submit" variant="primary" size="sm" disabled={backendOffline}>
                Authenticate ML Session
              </Button>
            </div>
            {authError && <div className="text-rose-400">{authError}</div>}
          </form>
        ) : (
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-mono text-slate-300">
            <div>Authenticated as <strong className="text-white">{currentUser.username}</strong> ({currentUser.role}).</div>
            <div className="flex flex-wrap gap-2">
              <Badge variant={isAdmin ? 'emerald' : 'slate'} size="xs">Train & Promote: {isAdmin ? 'ALLOWED' : 'ADMIN ONLY'}</Badge>
              <Badge variant={canPredict ? 'emerald' : 'slate'} size="xs">Run Inference: {canPredict ? 'ALLOWED' : 'DENIED'}</Badge>
              <Badge variant="sky" size="xs">Active Models: {activeModelsCount} / 5</Badge>
            </div>
          </div>
        )}
      </Card>

      {pageError && (
        <div className="p-3 rounded border border-rose-800 bg-rose-950/30 text-rose-300 text-xs font-mono">
          {pageError}
        </div>
      )}

      {currentUser && (
        <>
          {/* Responsive Tab Navigation */}
          <div className="flex flex-wrap gap-2 border-b border-railway-border pb-2">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setActiveTab(t.id)}
                className={`px-3 py-1.5 rounded text-xs font-mono transition-colors ${
                  activeTab === t.id
                    ? 'bg-amber-500/20 text-amber-300 border border-amber-500/60 font-semibold'
                    : 'bg-railway-surface text-slate-400 border border-railway-border hover:text-white'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          {activeTab === 'overview' && (
            <div className="space-y-6">
              <Card
                title="PostgreSQL Historical Data Sufficiency Audit"
                subtitle={sufficiency?.historical_vs_synthetic_policy || 'Evaluating available database evidence...'}
                icon={BrainCircuit}
                action={
                  isAdmin && (
                    <Button
                      type="button"
                      variant="primary"
                      size="sm"
                      icon={Sparkles}
                      disabled={isTrainingAll}
                      onClick={async () => {
                        setIsTrainingAll(true);
                        setPageError(null);
                        try {
                          await mlApi.trainAllExperiments(42);
                          await loadWorkspace();
                          setActiveTab('registry');
                        } catch (err) {
                          setPageError(err.message);
                        } finally {
                          setIsTrainingAll(false);
                        }
                      }}
                    >
                      {isTrainingAll ? 'Training 5 Models...' : 'Train All 5 Experiments (ADMIN)'}
                    </Button>
                  )
                }
              >
                {sufficiency && (
                  <div className="space-y-4 text-xs font-mono">
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                      <div className="p-3 rounded bg-railway-darkest border border-railway-border">
                        <div className="text-slate-400 text-[10px]">SCHEDULED TRAINS</div>
                        <div className="text-xl font-bold text-white">{sufficiency.database_counts?.trains}</div>
                      </div>
                      <div className="p-3 rounded bg-railway-darkest border border-railway-border">
                        <div className="text-slate-400 text-[10px]">MAINTENANCE BLOCKS</div>
                        <div className="text-xl font-bold text-white">{sufficiency.database_counts?.maintenance_blocks}</div>
                      </div>
                      <div className="p-3 rounded bg-railway-darkest border border-railway-border">
                        <div className="text-slate-400 text-[10px]">SIM EVALUATIONS</div>
                        <div className="text-xl font-bold text-white">{sufficiency.database_counts?.scheduling_evaluations}</div>
                      </div>
                      <div className="p-3 rounded bg-railway-darkest border border-railway-border">
                        <div className="text-slate-400 text-[10px]">REGISTERED ML MODELS</div>
                        <div className="text-xl font-bold text-sky-300">{models.length} ({activeModelsCount} active)</div>
                      </div>
                    </div>

                    <div className="overflow-x-auto">
                      <table className="w-full text-left">
                        <thead className="border-b border-railway-border text-slate-400">
                          <tr>
                            <th className="py-2 pr-3">Task</th>
                            <th className="py-2 pr-3">Historical Status</th>
                            <th className="py-2 pr-3">Execution Mode</th>
                            <th className="py-2">Gap Explanation</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-railway-border/50">
                          {(sufficiency.tasks || []).map((t) => (
                            <tr key={t.prediction_task}>
                              <td className="py-2 pr-3 text-white font-semibold">{t.prediction_task}</td>
                              <td className="py-2 pr-3">
                                <Badge variant="amber" size="xs">{t.historical_status}</Badge>
                              </td>
                              <td className="py-2 pr-3">
                                <Badge variant={t.synthetic_experiment_supported ? 'sky' : 'slate'} size="xs">
                                  {t.recommended_environment}
                                </Badge>
                              </td>
                              <td className="py-2 text-slate-300">{t.missing_labels_reason}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </Card>
            </div>
          )}

          {activeTab === 'delay' && (
            <DelayRiskPanel
              scenarios={scenarios}
              canPredict={canPredict}
              onPredictTrainDelay={(p) => mlApi.predictTrainDelay(p).then((r) => { loadWorkspace(); return r; })}
              onPredictScenario={(p) => mlApi.predictScenarioDelays(p)}
            />
          )}

          {activeTab === 'forecast' && (
            <ForecastImpactPanel
              canPredict={canPredict}
              onForecastDensity={(p) => mlApi.forecastTrafficDensity(p)}
              onPredictImpact={(p) => mlApi.predictMaintenanceImpact(p)}
            />
          )}

          {activeTab === 'anomalies' && (
            <AnomalyAndAssetPanel
              canPredict={canPredict}
              indicators={indicators}
              onDetectAnomalies={(p) => mlApi.detectAnomalies(p)}
            />
          )}

          {activeTab === 'registry' && (
            <RegistryMonitoringPanel
              models={models}
              predictions={predictions}
              isAdmin={isAdmin}
              canRecordOutcome={canRecordOutcome}
              onTrainSingle={async (task) => {
                await mlApi.trainModel({ task_type: task, seed: 42 });
                await loadWorkspace();
              }}
              onPromoteModel={async (uid) => {
                await mlApi.promoteModel(uid);
                await loadWorkspace();
              }}
              onArchiveModel={async (uid) => {
                await mlApi.archiveModel(uid);
                await loadWorkspace();
              }}
              onCheckMonitoring={(uid) => mlApi.getMonitoring(uid)}
              onRecordOutcome={async (uid, val) => {
                await mlApi.recordActualOutcome(uid, val);
                await loadWorkspace();
              }}
            />
          )}
        </>
      )}
    </div>
  );
}
