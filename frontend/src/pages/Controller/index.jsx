import React, { useState } from 'react';
import {
  ShieldAlert,
  Calendar,
  Layers,
  Wrench,
  Train,
  CheckCircle2,
  FileSpreadsheet
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import FutureNotice from '../../components/common/FutureNotice';
import ScenarioSelector from '../../components/timetable/ScenarioSelector';
import ImportModal from '../../components/timetable/ImportModal';
import ExportModal from '../../components/timetable/ExportModal';
import TrainModal from '../../components/timetable/TrainModal';
import TimetableTable from '../../components/timetable/TimetableTable';
import MaintenanceDraftForm from '../../components/controller/MaintenanceDraftForm';
import DraftManagementList from '../../components/controller/DraftManagementList';
import RecommendationReviewPanel from '../../components/controller/RecommendationReviewPanel';
import { useScenario } from '../../context/ScenarioContext';

export default function Controller() {
  const {
    activeScenario,
    importTrains,
    createScenario,
    addTrain,
    updateTrain,
    deleteTrain,
    maintenanceDrafts,
    activeDraftId,
    activeDraft,
    setActiveDraftId,
    saveDraft,
    deleteDraft,
    resetDrafts,
    evaluationResult,
    candidateWindows,
    evaluateCurrentDraft
  } = useScenario();

  const [isImportOpen, setIsImportOpen] = useState(false);
  const [isExportOpen, setIsExportOpen] = useState(false);
  const [isTrainModalOpen, setIsTrainModalOpen] = useState(false);
  const [trainToEdit, setTrainToEdit] = useState(null);
  const [activeTab, setActiveTab] = useState('SCHEDULING'); // 'SCHEDULING' | 'TIMETABLE'

  const handleSelectDraft = (draft) => {
    setActiveDraftId(draft.id);
    evaluateCurrentDraft(draft);
  };

  const handleNewDraft = () => {
    const newDraft = {
      id: `DRAFT-${Date.now()}`,
      block_code: `BLK-${Date.now().toString().slice(-4)}`,
      title: 'New Corridor Maintenance Block',
      corridor_name: activeScenario?.corridor || 'Northern Corridor (NDLS - CNB)',
      track_section_id: 'SEC-NDLS-GZB-UP',
      direction: 'UP',
      maintenance_type: 'Track Renewal',
      start_time: '02:00',
      end_time: '05:00',
      requested_duration_minutes: 180,
      priority: 'High',
      preferred_alternative: 'LOOP-GZB-01',
      description: '',
      notes: ''
    };
    saveDraft(newDraft);
    evaluateCurrentDraft(newDraft);
  };

  const handleApplyCandidate = (candidate) => {
    if (!activeDraft) return;
    const updated = {
      ...activeDraft,
      start_time: candidate.startTime,
      end_time: candidate.endTime,
      requested_duration_minutes: candidate.durationMinutes
    };
    saveDraft(updated);
    evaluateCurrentDraft(updated);
  };

  const handleOpenAddTrain = () => {
    setTrainToEdit(null);
    setIsTrainModalOpen(true);
  };

  const handleOpenEditTrain = (train) => {
    setTrainToEdit(train);
    setIsTrainModalOpen(true);
  };

  const handleSaveTrain = (trainData) => {
    if (trainToEdit) {
      updateTrain(trainData);
    } else {
      addTrain(trainData);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Section Controller Workspace"
        description="Interactive maintenance block scheduling, timetable conflict preview, and corridor decision-support."
        badgeText="DECISION SUPPORT"
        badgeVariant="amber"
      />

      <FutureNotice
        phase="Phase 2 Prototype"
        feature="Deterministic Track Conflict Simulation"
        description="All block recommendations and timetable evaluations are generated locally for simulation. No physical interlocking or live signaling control is performed."
      />

      {/* Global Timetable Scenario Switcher */}
      <ScenarioSelector
        onOpenImport={() => setIsImportOpen(true)}
        onOpenExport={() => setIsExportOpen(true)}
      />

      {/* Controller Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-[#20304f] pb-1 text-xs font-mono">
        <button
          onClick={() => setActiveTab('SCHEDULING')}
          className={`flex items-center gap-2 px-4 py-2 rounded-t transition-colors ${
            activeTab === 'SCHEDULING'
              ? 'bg-[#111a2e] border-t-2 border-rail-amber text-rail-amber font-semibold'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          <Wrench className="w-4 h-4" />
          <span>BLOCK SCHEDULING & CONFLICT PREVIEW</span>
        </button>

        <button
          onClick={() => setActiveTab('TIMETABLE')}
          className={`flex items-center gap-2 px-4 py-2 rounded-t transition-colors ${
            activeTab === 'TIMETABLE'
              ? 'bg-[#111a2e] border-t-2 border-rail-amber text-rail-amber font-semibold'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          <Train className="w-4 h-4" />
          <span>TIMETABLE EXPLORER ({activeScenario?.trains?.length || 0} TRAINS)</span>
        </button>
      </div>

      {activeTab === 'SCHEDULING' ? (
        <div className="space-y-6">
          {/* Top Row: Draft Management List & Active Draft Form */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-1">
              <DraftManagementList
                drafts={maintenanceDrafts}
                activeDraftId={activeDraftId}
                onSelectDraft={handleSelectDraft}
                onNewDraft={handleNewDraft}
                onDeleteDraft={deleteDraft}
                onEvaluateDraft={evaluateCurrentDraft}
              />
            </div>

            <div className="lg:col-span-2">
              <MaintenanceDraftForm
                draftToEdit={activeDraft}
                onSaveDraft={saveDraft}
                onEvaluate={evaluateCurrentDraft}
                onReset={() => resetDrafts()}
              />
            </div>
          </div>

          {/* Bottom Section: Recommendation Review Panel */}
          <RecommendationReviewPanel
            evaluationResult={evaluationResult}
            candidateWindows={candidateWindows}
            onApplyCandidate={handleApplyCandidate}
          />
        </div>
      ) : (
        /* Timetable Tab */
        <TimetableTable
          trains={activeScenario?.trains || []}
          onAddTrain={handleOpenAddTrain}
          onEditTrain={handleOpenEditTrain}
          onDeleteTrain={deleteTrain}
        />
      )}

      {/* Import Modal */}
      <ImportModal
        isOpen={isImportOpen}
        onClose={() => setIsImportOpen(false)}
        onImportTrains={importTrains}
        onImportScenario={createScenario}
      />

      {/* Export Modal */}
      <ExportModal
        isOpen={isExportOpen}
        onClose={() => setIsExportOpen(false)}
        activeScenario={activeScenario}
      />

      {/* Add / Edit Train Modal */}
      <TrainModal
        isOpen={isTrainModalOpen}
        onClose={() => setIsTrainModalOpen(false)}
        onSave={handleSaveTrain}
        trainToEdit={trainToEdit}
        existingTrainNumbers={(activeScenario?.trains || []).map(t => t.train_number)}
      />
    </div>
  );
}
