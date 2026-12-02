import React, { useState, useEffect, useCallback } from 'react';
import {
  Database,
  Upload,
  Table2,
  ShieldCheck,
  History,
  KeyRound,
  LogOut,
  Plus,
  RefreshCw,
  ServerOff,
  Layers,
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import FutureNotice from '../../components/common/FutureNotice';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';
import DatasetUploadPanel from '../../components/datasets/DatasetUploadPanel';
import DatasetPreviewPanel from '../../components/datasets/DatasetPreviewPanel';
import DatasetValidationPanel from '../../components/datasets/DatasetValidationPanel';
import DatasetReviewPanel from '../../components/datasets/DatasetReviewPanel';
import DatasetHistoryPanel from '../../components/datasets/DatasetHistoryPanel';
import { useScenario } from '../../context/ScenarioContext';
import {
  authApi,
  dataSourceApi,
  datasetApi,
  fetchReadiness,
  getAuthToken,
} from '../../services/api';

const TABS = [
  { id: 'CATALOG', label: 'DATASETS & SOURCES', icon: Database },
  { id: 'UPLOAD', label: 'UPLOAD DATASET', icon: Upload },
  { id: 'PREVIEW', label: 'PREVIEW & MAPPING', icon: Table2 },
  { id: 'VALIDATION', label: 'VALIDATION & QUALITY', icon: ShieldCheck },
  { id: 'HISTORY', label: 'INGESTION HISTORY', icon: History },
];

export default function Datasets() {
  const { scenarios, refreshFromBackend } = useScenario();

  const [activeTab, setActiveTab] = useState('CATALOG');
  const [backendOffline, setBackendOffline] = useState(false);
  const [currentUser, setCurrentUser] = useState(null);
  const [usernameInput, setUsernameInput] = useState('controller_01');
  const [passwordInput, setPasswordInput] = useState('');
  const [authError, setAuthError] = useState(null);

  const [dataSources, setDataSources] = useState([]);
  const [datasets, setDatasets] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState(null);
  const [previewData, setPreviewData] = useState(null);
  const [validationReport, setValidationReport] = useState(null);
  const [historyEntries, setHistoryEntries] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isBusy, setIsBusy] = useState(false);
  const [globalError, setGlobalError] = useState(null);

  // New DataSource modal/form state
  const [showNewSourceForm, setShowNewSourceForm] = useState(false);
  const [newSourceForm, setNewSourceForm] = useState({
    source_identifier: '',
    source_type: 'CSV_UPLOAD',
    name: '',
    dataset_category: 'TRAIN_TIMETABLE',
    file_format: 'CSV',
    version: '1.0',
    source_provenance: '',
  });

  const loadWorkspace = useCallback(async () => {
    setIsLoading(true);
    setGlobalError(null);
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
        setDataSources([]);
        setDatasets([]);
        setIsLoading(false);
        return;
      }

      const profile = await authApi.getProfile();
      setCurrentUser(profile);

      const [sourcesRes, datasetsRes] = await Promise.all([
        dataSourceApi.list(),
        datasetApi.list(),
      ]);
      setDataSources(Array.isArray(sourcesRes) ? sourcesRes : []);
      const list = Array.isArray(datasetsRes) ? datasetsRes : [];
      setDatasets(list);

      if (list.length > 0 && !selectedDataset) {
        await loadDatasetDetails(list[0].dataset_uid);
      }
    } catch (err) {
      if (err.status === 401) {
        authApi.logout();
        setCurrentUser(null);
      } else {
        setGlobalError(err.message);
      }
    } finally {
      setIsLoading(false);
    }
  }, [selectedDataset]);

  const loadDatasetDetails = async (datasetUid) => {
    try {
      const [detail, prev, val, hist] = await Promise.all([
        datasetApi.get(datasetUid),
        datasetApi.getPreview(datasetUid),
        datasetApi.getValidation(datasetUid),
        datasetApi.getHistory(datasetUid),
      ]);
      setSelectedDataset(detail);
      setPreviewData(prev);
      setValidationReport(val);
      setHistoryEntries(Array.isArray(hist) ? hist : []);
    } catch (err) {
      setGlobalError(err.message);
    }
  };

  useEffect(() => {
    loadWorkspace();
  }, []);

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
    setDataSources([]);
    setDatasets([]);
    setSelectedDataset(null);
    setPreviewData(null);
    setValidationReport(null);
    setHistoryEntries([]);
  };

  const handleUpload = async (formData) => {
    setIsBusy(true);
    try {
      const uploaded = await datasetApi.upload(formData);
      const datasetsRes = await datasetApi.list();
      setDatasets(Array.isArray(datasetsRes) ? datasetsRes : []);
      await loadDatasetDetails(uploaded.dataset_uid);
      setActiveTab('PREVIEW');
    } finally {
      setIsBusy(false);
    }
  };

  const handleApprove = async (uid, notes) => {
    setIsBusy(true);
    try {
      await datasetApi.approve(uid, notes);
      await loadDatasetDetails(uid);
      const list = await datasetApi.list();
      setDatasets(list);
    } finally {
      setIsBusy(false);
    }
  };

  const handleReject = async (uid, reason) => {
    setIsBusy(true);
    try {
      await datasetApi.reject(uid, reason);
      await loadDatasetDetails(uid);
      const list = await datasetApi.list();
      setDatasets(list);
    } finally {
      setIsBusy(false);
    }
  };

  const handleImport = async (uid, payload) => {
    setIsBusy(true);
    try {
      const result = await datasetApi.importDataset(uid, payload);
      await loadDatasetDetails(uid);
      const [list, sources] = await Promise.all([datasetApi.list(), dataSourceApi.list()]);
      setDatasets(list);
      setDataSources(sources);
      if (refreshFromBackend) {
        await refreshFromBackend();
      }
      return result;
    } finally {
      setIsBusy(false);
    }
  };

  const handleRevalidate = async (uid) => {
    setIsBusy(true);
    try {
      await datasetApi.validate(uid);
      await loadDatasetDetails(uid);
      const list = await datasetApi.list();
      setDatasets(list);
    } finally {
      setIsBusy(false);
    }
  };

  const handleCreateSource = async (e) => {
    e.preventDefault();
    setGlobalError(null);
    try {
      await dataSourceApi.create(newSourceForm);
      setShowNewSourceForm(false);
      setNewSourceForm({
        source_identifier: '',
        source_type: 'CSV_UPLOAD',
        name: '',
        dataset_category: 'TRAIN_TIMETABLE',
        file_format: 'CSV',
        version: '1.0',
        source_provenance: '',
      });
      const sources = await dataSourceApi.list();
      setDataSources(sources);
    } catch (err) {
      setGlobalError(err.message);
    }
  };

  const role = currentUser?.role?.toUpperCase() || '';
  const canUpload = ['ADMIN', 'CONTROLLER', 'OPERATOR'].includes(role);
  const canApproveOrImport = ['ADMIN', 'CONTROLLER'].includes(role);
  const isAdmin = role === 'ADMIN';

  return (
    <div className="space-y-6">
      <PageHeader
        title="Railway Data Ingestion & Quality Hub"
        description="Structured CSV/JSON dataset ingestion, canonical normalization, domain rule validation, quality scoring, and PostgreSQL workflow integration."
        badgeText="DATA PIPELINE"
        badgeVariant="amber"
        actions={
          <Button
            variant="outline"
            size="sm"
            onClick={loadWorkspace}
            disabled={isLoading}
            icon={RefreshCw}
          >
            {isLoading ? 'Syncing...' : 'Refresh Pipeline'}
          </Button>
        }
      />

      <FutureNotice
        phase="Phase 4 Ingestion Pipeline"
        feature="Untrusted Dataset Validation & Controlled Persistence"
        description="Datasets shown here are synthetic or user-uploaded files. RailOpt AI does not connect directly to live Indian Railways operational feeds. SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION."
      />

      {/* Explicit Offline Warning */}
      {backendOffline && (
        <div className="p-4 rounded-lg border border-rose-800/80 bg-rose-950/30 text-rose-200 flex items-center gap-3 text-xs font-mono">
          <ServerOff className="w-5 h-5 text-rose-400 shrink-0" />
          <div>
            <div className="font-bold text-rose-300 uppercase">Backend & PostgreSQL Offline</div>
            <div>
              FastAPI backend or PostgreSQL database is currently unreachable. Uploads, validations, and PostgreSQL persistence cannot execute until backend services are running.
            </div>
          </div>
        </div>
      )}

      {/* Auth / RBAC Session Banner */}
      <Card
        title="Authorization & Role Session"
        subtitle="Role-Based Access Control (ADMIN, CONTROLLER, OPERATOR, AUDITOR)"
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
              Protected Phase 4 ingestion endpoints require a valid JWT Bearer session. Seeded prototype accounts: <span className="text-amber-300">controller_01</span>, <span className="text-amber-300">admin_01</span>, <span className="text-amber-300">operator_01</span>, <span className="text-amber-300">auditor_01</span>.
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <input
                type="text"
                aria-label="Username"
                value={usernameInput}
                onChange={(e) => setUsernameInput(e.target.value)}
                placeholder="Username (e.g. controller_01)"
                className="bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
              />
              <input
                type="password"
                aria-label="Password"
                value={passwordInput}
                onChange={(e) => setPasswordInput(e.target.value)}
                placeholder="Enter password"
                className="bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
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
              <Badge variant={canUpload ? 'emerald' : 'slate'} size="xs">
                Upload: {canUpload ? 'ALLOWED' : 'DENIED'}
              </Badge>
              <Badge variant={canApproveOrImport ? 'emerald' : 'slate'} size="xs">
                Approve/Import: {canApproveOrImport ? 'ALLOWED' : 'DENIED'}
              </Badge>
              <Badge variant={isAdmin ? 'emerald' : 'slate'} size="xs">
                Manage Sources: {isAdmin ? 'ALLOWED' : 'READ-ONLY'}
              </Badge>
            </div>
          </div>
        )}
      </Card>

      {globalError && (
        <div className="p-3 rounded border border-rose-800/80 bg-rose-950/30 text-rose-300 text-xs font-mono">
          {globalError}
        </div>
      )}

      {/* Navigation Tabs */}
      {currentUser && (
        <>
          <div className="flex flex-wrap items-center gap-2 border-b border-railway-border pb-1 text-xs font-mono">
            {TABS.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-2 px-4 py-2 rounded-t transition-colors ${
                    isActive
                      ? 'bg-railway-surface border-t-2 border-amber-400 text-amber-300 font-semibold'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>

          {/* Tab Content */}
          {activeTab === 'CATALOG' && (
            <div className="space-y-6">
              {/* Datasets List */}
              <Card
                title={`Ingested Datasets (${datasets.length})`}
                subtitle="Click any dataset row to inspect preview, validation issues, and approval controls"
                icon={Database}
                action={
                  canUpload && (
                    <Button variant="primary" size="sm" icon={Upload} onClick={() => setActiveTab('UPLOAD')}>
                      New Upload
                    </Button>
                  )
                }
              >
                {datasets.length === 0 ? (
                  <div className="text-xs font-mono text-slate-400 py-8 text-center">
                    No datasets uploaded yet. Use the Upload Dataset tab to ingest CSV or JSON files.
                  </div>
                ) : (
                  <div className="overflow-x-auto border border-railway-border rounded">
                    <table className="w-full text-left text-xs font-mono">
                      <thead>
                        <tr className="bg-railway-darkest border-b border-railway-border text-slate-400 uppercase text-[10px]">
                          <th className="py-2.5 px-3">Dataset Name / ID</th>
                          <th className="py-2.5 px-3">Category / Format</th>
                          <th className="py-2.5 px-3">Version</th>
                          <th className="py-2.5 px-3">Records</th>
                          <th className="py-2.5 px-3">Quality Score</th>
                          <th className="py-2.5 px-3">Validation</th>
                          <th className="py-2.5 px-3">Status</th>
                          <th className="py-2.5 px-3">Uploaded</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-railway-border/40">
                        {datasets.map((ds) => {
                          const isSelected = selectedDataset?.dataset_uid === ds.dataset_uid;
                          return (
                            <tr
                              key={ds.dataset_uid}
                              onClick={() => loadDatasetDetails(ds.dataset_uid)}
                              className={`cursor-pointer transition-colors ${
                                isSelected ? 'bg-amber-950/20' : 'hover:bg-railway-card/40'
                              }`}
                            >
                              <td className="py-2.5 px-3">
                                <div className="font-semibold text-white">{ds.name}</div>
                                <div className="text-[10px] text-amber-400">{ds.dataset_uid}</div>
                              </td>
                              <td className="py-2.5 px-3 text-slate-300">
                                <div>{ds.dataset_category}</div>
                                <div className="text-[10px] text-slate-500">{ds.file_format}</div>
                              </td>
                              <td className="py-2.5 px-3 text-slate-300">v{ds.version}</td>
                              <td className="py-2.5 px-3 text-slate-200">
                                {ds.record_count} ({ds.valid_record_count} valid)
                              </td>
                              <td className="py-2.5 px-3 font-bold text-amber-300">
                                {ds.quality_score != null ? `${ds.quality_score.toFixed(1)}%` : '-'}
                              </td>
                              <td className="py-2.5 px-3">
                                <Badge
                                  variant={
                                    ds.validation_status === 'PASSED'
                                      ? 'emerald'
                                      : ds.validation_status === 'PASSED_WITH_WARNINGS'
                                      ? 'amber'
                                      : 'rose'
                                  }
                                  size="xs"
                                >
                                  {ds.validation_status}
                                </Badge>
                              </td>
                              <td className="py-2.5 px-3">
                                <Badge
                                  variant={
                                    ds.status === 'IMPORTED' || ds.status === 'APPROVED'
                                      ? 'emerald'
                                      : ds.status === 'REJECTED' || ds.status === 'VALIDATION_FAILED'
                                      ? 'rose'
                                      : 'amber'
                                  }
                                  size="xs"
                                >
                                  {ds.status}
                                </Badge>
                              </td>
                              <td className="py-2.5 px-3 text-slate-400 whitespace-nowrap">
                                {new Date(ds.uploaded_at).toLocaleDateString()}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </Card>

              {/* Selected Dataset Review & Integration Console */}
              {selectedDataset && (
                <DatasetReviewPanel
                  dataset={selectedDataset}
                  preview={previewData}
                  scenarios={scenarios}
                  canApproveOrImport={canApproveOrImport}
                  onApprove={handleApprove}
                  onReject={handleReject}
                  onImport={handleImport}
                  onRevalidate={handleRevalidate}
                  isBusy={isBusy}
                />
              )}

              {/* Registered Data Sources */}
              <Card
                title={`Registered Data Sources (${dataSources.length})`}
                subtitle="Synthetic baselines, user CSV/JSON feeds, and authorized external sources"
                icon={Layers}
                action={
                  isAdmin && (
                    <Button
                      variant="outline"
                      size="sm"
                      icon={Plus}
                      onClick={() => setShowNewSourceForm(!showNewSourceForm)}
                    >
                      Register Data Source
                    </Button>
                  )
                }
              >
                {showNewSourceForm && isAdmin && (
                  <form onSubmit={handleCreateSource} className="mb-4 p-4 rounded bg-railway-darkest border border-railway-border space-y-3 font-mono text-xs">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                      <input
                        type="text"
                        required
                        placeholder="Source ID (e.g. CSV-NR-2026)"
                        value={newSourceForm.source_identifier}
                        onChange={(e) => setNewSourceForm({ ...newSourceForm, source_identifier: e.target.value })}
                        className="bg-railway-surface border border-railway-border rounded px-3 py-1.5 text-slate-200"
                      />
                      <input
                        type="text"
                        required
                        placeholder="Source Display Name"
                        value={newSourceForm.name}
                        onChange={(e) => setNewSourceForm({ ...newSourceForm, name: e.target.value })}
                        className="bg-railway-surface border border-railway-border rounded px-3 py-1.5 text-slate-200"
                      />
                      <select
                        value={newSourceForm.source_type}
                        onChange={(e) => setNewSourceForm({ ...newSourceForm, source_type: e.target.value })}
                        className="bg-railway-surface border border-railway-border rounded px-3 py-1.5 text-slate-200"
                      >
                        <option value="CSV_UPLOAD">CSV_UPLOAD</option>
                        <option value="JSON_UPLOAD">JSON_UPLOAD</option>
                        <option value="SYNTHETIC">SYNTHETIC</option>
                        <option value="EXTERNAL_IMPORT">EXTERNAL_IMPORT</option>
                      </select>
                    </div>
                    <div className="flex justify-end gap-2">
                      <Button variant="outline" size="sm" onClick={() => setShowNewSourceForm(false)}>
                        Cancel
                      </Button>
                      <Button type="submit" variant="primary" size="sm">
                        Save Data Source
                      </Button>
                    </div>
                  </form>
                )}

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 font-mono text-xs">
                  {dataSources.map((src) => (
                    <div key={src.source_identifier} className="p-3 rounded bg-railway-darkest border border-railway-border space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-amber-300">{src.source_identifier}</span>
                        <Badge variant="sky" size="xs">{src.source_type}</Badge>
                      </div>
                      <div className="text-slate-100 font-semibold">{src.name}</div>
                      <div className="text-[11px] text-slate-400">
                        Category: {src.dataset_category} · Version: v{src.version} · Records: {src.record_count} · Quality: {src.quality_status}
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          )}

          {activeTab === 'UPLOAD' && (
            <DatasetUploadPanel
              dataSources={dataSources}
              scenarios={scenarios}
              onUpload={handleUpload}
              isUploading={isBusy}
              canUpload={canUpload}
              backendOffline={backendOffline}
            />
          )}

          {activeTab === 'PREVIEW' && <DatasetPreviewPanel preview={previewData} />}

          {activeTab === 'VALIDATION' && <DatasetValidationPanel report={validationReport} />}

          {activeTab === 'HISTORY' && <DatasetHistoryPanel history={historyEntries} />}
        </>
      )}
    </div>
  );
}
