import React, { useState } from 'react';
import { useScenario } from '../../context/ScenarioContext';
import { Layers, Copy, RotateCcw, Plus, Download, Upload, Trash2, CheckCircle2 } from 'lucide-react';
import Button from '../common/Button';
import Badge from '../common/Badge';

export default function ScenarioSelector({ onOpenImport, onOpenExport }) {
  const {
    scenarios,
    activeScenarioId,
    activeScenario,
    switchScenario,
    createScenario,
    duplicateScenario,
    deleteScenario,
    resetScenarios
  } = useScenario();

  const [isCreating, setIsCreating] = useState(false);
  const [newScenarioName, setNewScenarioName] = useState('');
  const [feedback, setFeedback] = useState('');

  const showNotification = (msg) => {
    setFeedback(msg);
    setTimeout(() => setFeedback(''), 3000);
  };

  const handleCreateNew = (e) => {
    e.preventDefault();
    if (!newScenarioName.trim()) return;
    createScenario({
      name: newScenarioName.trim(),
      description: 'Custom railway operations timetable scenario',
      corridor: 'Northern Corridor (NDLS - CNB)',
      trains: []
    });
    setNewScenarioName('');
    setIsCreating(false);
    showNotification('Scenario created successfully');
  };

  const handleDuplicate = () => {
    if (!activeScenario) return;
    const dup = duplicateScenario(activeScenario.id);
    if (dup) {
      showNotification(`Duplicated as "${dup.name}"`);
    }
  };

  const handleDelete = () => {
    if (!activeScenario) return;
    if (activeScenario.isDefault) {
      alert('Default baseline scenarios cannot be deleted.');
      return;
    }
    if (window.confirm(`Delete scenario "${activeScenario.name}"?`)) {
      deleteScenario(activeScenario.id);
      showNotification('Scenario deleted');
    }
  };

  const handleReset = () => {
    if (window.confirm('Reset all scenarios to default baseline configuration? Any custom scenarios will be removed.')) {
      resetScenarios();
      showNotification('Reset to defaults');
    }
  };

  return (
    <div className="bg-[#111a2e] border border-[#20304f] rounded-lg p-4 mb-6 shadow-md">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        {/* Scenario Selection Dropdown & Info */}
        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
          <div className="flex items-center gap-2 text-rail-amber font-mono font-medium text-sm">
            <Layers className="w-5 h-5" />
            <span>TIMETABLE SCENARIO:</span>
          </div>

          <div className="relative">
            <select
              aria-label="Select Timetable Scenario"
              value={activeScenarioId}
              onChange={(e) => switchScenario(e.target.value)}
              className="bg-[#0b1220] border border-[#20304f] text-gray-200 text-sm rounded-md px-3 py-1.5 focus:outline-none focus:border-rail-amber transition-colors cursor-pointer pr-8 font-mono"
            >
              {scenarios.map((scen) => (
                <option key={scen.id} value={scen.id}>
                  {scen.name} ({scen.trains ? scen.trains.length : 0} trains)
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <Badge variant={activeScenario?.isDefault ? 'default' : 'warning'}>
              {activeScenario?.isDefault ? 'BASELINE' : 'CUSTOM'}
            </Badge>
            <span className="text-xs text-gray-400 font-mono">
              {activeScenario?.trains?.length || 0} TRAINS LOADED
            </span>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex flex-wrap items-center gap-2">
          {isCreating ? (
            <form onSubmit={handleCreateNew} className="flex items-center gap-2">
              <input
                type="text"
                placeholder="Scenario Name..."
                value={newScenarioName}
                onChange={(e) => setNewScenarioName(e.target.value)}
                autoFocus
                className="bg-[#0b1220] border border-[#20304f] text-gray-200 text-xs rounded px-2.5 py-1.5 focus:border-rail-amber focus:outline-none"
              />
              <Button type="submit" size="sm" variant="primary">
                Save
              </Button>
              <Button type="button" size="sm" variant="ghost" onClick={() => setIsCreating(false)}>
                Cancel
              </Button>
            </form>
          ) : (
            <Button
              size="sm"
              variant="outline"
              onClick={() => setIsCreating(true)}
              className="text-xs flex items-center gap-1.5"
            >
              <Plus className="w-3.5 h-3.5 text-rail-amber" />
              <span>New</span>
            </Button>
          )}

          <Button
            size="sm"
            variant="outline"
            onClick={handleDuplicate}
            className="text-xs flex items-center gap-1.5"
            title="Duplicate current scenario"
          >
            <Copy className="w-3.5 h-3.5 text-blue-400" />
            <span>Duplicate</span>
          </Button>

          {onOpenImport && (
            <Button
              size="sm"
              variant="outline"
              onClick={onOpenImport}
              className="text-xs flex items-center gap-1.5"
              title="Import timetable from CSV or JSON"
            >
              <Upload className="w-3.5 h-3.5 text-emerald-400" />
              <span>Import</span>
            </Button>
          )}

          {onOpenExport && (
            <Button
              size="sm"
              variant="outline"
              onClick={onOpenExport}
              className="text-xs flex items-center gap-1.5"
              title="Export timetable to CSV or JSON"
            >
              <Download className="w-3.5 h-3.5 text-cyan-400" />
              <span>Export</span>
            </Button>
          )}

          {!activeScenario?.isDefault && (
            <Button
              size="sm"
              variant="outline"
              onClick={handleDelete}
              className="text-xs flex items-center gap-1.5 text-rose-400 hover:text-rose-300"
              title="Delete scenario"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>Delete</span>
            </Button>
          )}

          <Button
            size="sm"
            variant="ghost"
            onClick={handleReset}
            className="text-xs flex items-center gap-1 text-gray-400 hover:text-gray-200"
            title="Reset all scenarios to defaults"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset</span>
          </Button>
        </div>
      </div>

      {feedback && (
        <div className="mt-2.5 flex items-center gap-1.5 text-xs text-emerald-400 font-mono">
          <CheckCircle2 className="w-3.5 h-3.5" />
          <span>{feedback}</span>
        </div>
      )}
    </div>
  );
}
