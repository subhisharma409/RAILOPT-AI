import React, { useState } from 'react';
import { Upload, FileSpreadsheet, AlertTriangle, CheckCircle2, FileJson } from 'lucide-react';
import Card from '../common/Card';
import Button from '../common/Button';
import Badge from '../common/Badge';

const MAX_SIZE_BYTES = 5 * 1024 * 1024;

export default function DatasetUploadPanel({
  dataSources = [],
  scenarios = [],
  onUpload,
  isUploading = false,
  canUpload = true,
  backendOffline = false,
}) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [datasetCategory, setDatasetCategory] = useState('TRAIN_TIMETABLE');
  const [version, setVersion] = useState('1.0');
  const [dataSourceIdentifier, setDataSourceIdentifier] = useState('');
  const [targetScenarioId, setTargetScenarioId] = useState('');
  const [localError, setLocalError] = useState(null);

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    setLocalError(null);
    if (!file) {
      setSelectedFile(null);
      return;
    }

    const lower = file.name.toLowerCase();
    if (!lower.endsWith('.csv') && !lower.endsWith('.json')) {
      setLocalError('Unsupported file extension. Only .csv and .json datasets are allowed.');
      setSelectedFile(null);
      return;
    }
    if (file.size === 0) {
      setLocalError('Selected file is empty (0 bytes).');
      setSelectedFile(null);
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      setLocalError('File exceeds maximum 5 MB upload limit.');
      setSelectedFile(null);
      return;
    }

    setSelectedFile(file);
    if (!name.trim()) {
      setName(file.name.replace(/\.(csv|json)$/i, ''));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLocalError(null);
    if (!selectedFile) {
      setLocalError('Please choose a CSV or JSON file before uploading.');
      return;
    }

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('name', name.trim() || selectedFile.name);
    if (description.trim()) formData.append('description', description.trim());
    formData.append('dataset_category', datasetCategory);
    formData.append('version', version.trim() || '1.0');
    if (dataSourceIdentifier) formData.append('data_source_identifier', dataSourceIdentifier);
    if (targetScenarioId) formData.append('target_scenario_id', targetScenarioId);

    try {
      await onUpload(formData);
      setSelectedFile(null);
      setName('');
      setDescription('');
    } catch (err) {
      setLocalError(err.message || 'Upload failed.');
    }
  };

  return (
    <Card
      title="Upload Railway Dataset"
      subtitle="Ingest CSV or JSON timetable, station, track section, or maintenance block datasets"
      icon={Upload}
      action={<Badge variant="amber" size="xs">MAX 5 MB · UTF-8</Badge>}
    >
      <form onSubmit={handleSubmit} className="space-y-4 font-mono text-xs">
        {backendOffline && (
          <div className="p-3 rounded border border-rose-800/80 bg-rose-950/30 text-rose-200 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>Backend API is offline. Datasets cannot be validated or persisted to PostgreSQL.</span>
          </div>
        )}

        {!canUpload && !backendOffline && (
          <div className="p-3 rounded border border-amber-800/80 bg-amber-950/30 text-amber-200 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
            <span>Your current role has read-only permissions. Sign in as OPERATOR, CONTROLLER, or ADMIN to upload datasets.</span>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-slate-400 mb-1">Dataset Name *</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Winter Fog Timetable Revision"
              className="w-full bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
              disabled={!canUpload || backendOffline}
            />
          </div>

          <div>
            <label className="block text-slate-400 mb-1">Dataset Category *</label>
            <select
              aria-label="Dataset Category"
              value={datasetCategory}
              onChange={(e) => setDatasetCategory(e.target.value)}
              className="w-full bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
              disabled={!canUpload || backendOffline}
            >
              <option value="TRAIN_TIMETABLE">Train Timetable (TRAIN_TIMETABLE)</option>
              <option value="STATIONS">Stations Catalog (STATIONS)</option>
              <option value="TRACK_SECTIONS">Track Sections Topology (TRACK_SECTIONS)</option>
              <option value="MAINTENANCE_BLOCKS">Maintenance Block Drafts (MAINTENANCE_BLOCKS)</option>
            </select>
          </div>

          <div>
            <label className="block text-slate-400 mb-1">Data Source Provenance</label>
            <select
              aria-label="Data Source"
              value={dataSourceIdentifier}
              onChange={(e) => setDataSourceIdentifier(e.target.value)}
              className="w-full bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
              disabled={!canUpload || backendOffline}
            >
              <option value="">-- Direct Manual Upload --</option>
              {dataSources.map((src) => (
                <option key={src.source_identifier} value={src.source_identifier}>
                  {src.name} ({src.source_type})
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-slate-400 mb-1">Dataset Version</label>
              <input
                type="text"
                value={version}
                onChange={(e) => setVersion(e.target.value)}
                placeholder="1.0"
                className="w-full bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
                disabled={!canUpload || backendOffline}
              />
            </div>

            <div>
              <label className="block text-slate-400 mb-1">Check Conflicts Against</label>
              <select
                aria-label="Conflict Baseline Scenario"
                value={targetScenarioId}
                onChange={(e) => setTargetScenarioId(e.target.value)}
                className="w-full bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
                disabled={!canUpload || backendOffline}
              >
                <option value="">None (Standalone)</option>
                {scenarios.map((s) => (
                  <option key={s.id} value={s.scenario_id || s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <div>
          <label className="block text-slate-400 mb-1">Description / Provenance Notes</label>
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional description of dataset origin and expected changes..."
            className="w-full bg-railway-darkest border border-railway-border rounded px-3 py-2 text-slate-200 focus:outline-none focus:border-amber-500"
            disabled={!canUpload || backendOffline}
          />
        </div>

        <div className="border border-dashed border-railway-border rounded-lg p-4 bg-railway-darkest/60">
          <label className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 cursor-pointer">
            <div className="flex items-center gap-3">
              {selectedFile?.name.toLowerCase().endsWith('.json') ? (
                <FileJson className="w-6 h-6 text-amber-400 shrink-0" />
              ) : (
                <FileSpreadsheet className="w-6 h-6 text-amber-400 shrink-0" />
              )}
              <div>
                <div className="text-slate-200 font-semibold">
                  {selectedFile ? selectedFile.name : 'Select CSV or JSON Railway Dataset File'}
                </div>
                <div className="text-[11px] text-slate-400">
                  {selectedFile
                    ? `${(selectedFile.size / 1024).toFixed(1)} KB ready for schema validation`
                    : 'Supports .csv and .json up to 5 MB (max 5,000 records)'}
                </div>
              </div>
            </div>
            <input
              type="file"
              accept=".csv,.json,text/csv,application/json"
              onChange={handleFileChange}
              aria-label="Dataset File Input"
              className="text-xs text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded file:border file:border-railway-border file:bg-railway-card file:text-amber-300 hover:file:bg-railway-surface"
              disabled={!canUpload || backendOffline}
            />
          </label>
        </div>

        {localError && (
          <div className="p-3 rounded border border-rose-800/80 bg-rose-950/30 text-rose-300 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
            <span>{localError}</span>
          </div>
        )}

        <div className="flex items-center justify-between pt-2">
          <span className="text-[11px] text-slate-400 flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            Untrusted uploads are sandboxed, parsed, normalized, and validated prior to review.
          </span>
          <Button
            type="submit"
            variant="primary"
            size="sm"
            disabled={!canUpload || backendOffline || isUploading || !selectedFile}
            icon={Upload}
          >
            {isUploading ? 'Processing Pipeline...' : 'Upload & Validate Dataset'}
          </Button>
        </div>
      </form>
    </Card>
  );
}
