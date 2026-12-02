import React, { createContext, useContext, useState, useEffect, useMemo, useCallback } from 'react';
import { scenarioService, DEFAULT_SCENARIOS } from '../services/scenarioService';
import { maintenanceBlockService, DEFAULT_DRAFTS } from '../services/maintenanceBlockService';
import { schedulingPreviewService } from '../services/schedulingPreviewService';
import { scenarioApi, trainApi, maintenanceApi, schedulingApi } from '../services/api';

const ScenarioContext = createContext(null);

function normalizeScenario(s) {
  if (!s) return null;
  return {
    ...s,
    id: s.scenario_id || s.id,
    scenario_id: s.scenario_id || s.id,
    corridor: s.corridor_name || s.corridor || 'Northern Corridor (NDLS - CNB)',
    isDefault: s.is_default !== undefined ? s.is_default : s.isDefault,
    isCustom: s.is_custom !== undefined ? s.is_custom : s.isCustom,
    trains: (s.trains || []).map(t => ({
      ...t,
      id: t.id ? String(t.id) : `t-${t.train_number}`,
      status: t.status || 'SCHEDULED'
    }))
  };
}

function normalizeDraft(d) {
  if (!d) return null;
  return {
    ...d,
    id: d.id ? String(d.id) : (d.block_code || `draft-${Date.now()}`),
    block_code: d.block_code || (typeof d.id === 'string' && d.id.startsWith('BLK') ? d.id : `BLK-GEN-${Date.now()}`),
    corridor_name: d.corridor_name || 'Northern Corridor (NDLS - CNB)',
    direction: d.direction || 'UP',
    priority: d.priority || 'High',
    requested_duration_minutes: Number(d.requested_duration_minutes) || 180,
    status: d.status || 'DRAFT'
  };
}

export function ScenarioProvider({ children }) {
  const [scenarios, setScenarios] = useState(() => scenarioService.getAllScenarios().map(normalizeScenario));
  const [activeScenarioId, setActiveScenarioId] = useState(() => scenarioService.getActiveScenarioId());
  const [maintenanceDrafts, setMaintenanceDrafts] = useState(() => maintenanceBlockService.getAllDrafts().map(normalizeDraft));
  const [activeDraftId, setActiveDraftId] = useState(() => {
    const drafts = maintenanceBlockService.getAllDrafts();
    return drafts.length > 0 ? (drafts[0].id ? String(drafts[0].id) : drafts[0].block_code) : null;
  });
  const [evaluationResult, setEvaluationResult] = useState(null);
  const [candidateWindows, setCandidateWindows] = useState(null);
  const [isBackendConnected, setIsBackendConnected] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [backendError, setBackendError] = useState(null);

  // Sync with Backend on initial mount
  const refreshFromBackend = useCallback(async () => {
    try {
      setIsLoading(true);
      const backendScenarios = await scenarioApi.list();
      if (Array.isArray(backendScenarios) && backendScenarios.length > 0) {
        const activeId = activeScenarioId || backendScenarios[0].scenario_id;
        let fullDetail = null;
        try {
          fullDetail = await scenarioApi.get(activeId);
        } catch {}

        const fullScenarios = await Promise.all(
          backendScenarios.map(async (s) => {
            if (s.scenario_id === activeId && fullDetail) {
              return normalizeScenario(fullDetail);
            }
            try {
              const d = await scenarioApi.get(s.scenario_id);
              return normalizeScenario(d);
            } catch {
              return normalizeScenario(s);
            }
          })
        );

        setScenarios(fullScenarios);
        setIsBackendConnected(true);
        setBackendError(null);
      }

      const backendDrafts = await maintenanceApi.list();
      if (Array.isArray(backendDrafts) && backendDrafts.length > 0) {
        const normalized = backendDrafts.map(normalizeDraft);
        setMaintenanceDrafts(normalized);
        if (!activeDraftId || !normalized.some(d => d.id === activeDraftId || d.block_code === activeDraftId)) {
          setActiveDraftId(normalized[0].id);
        }
      }
    } catch (err) {
      setIsBackendConnected(false);
      setBackendError(err.message);
    } finally {
      setIsLoading(false);
    }
  }, [activeScenarioId, activeDraftId]);

  useEffect(() => {
    refreshFromBackend();
  }, []);

  // Active scenario object
  const activeScenario = useMemo(() => {
    return scenarios.find(s => s.id === activeScenarioId || s.scenario_id === activeScenarioId) || scenarios[0] || DEFAULT_SCENARIOS[0];
  }, [scenarios, activeScenarioId]);

  // Active draft object
  const activeDraft = useMemo(() => {
    return maintenanceDrafts.find(d => d.id === activeDraftId || d.block_code === activeDraftId) || maintenanceDrafts[0] || null;
  }, [maintenanceDrafts, activeDraftId]);

  // Sync active scenario selection
  const switchScenario = useCallback((id) => {
    setActiveScenarioId(id);
    scenarioService.setActiveScenarioId(id);
    // Background async sync
    scenarioApi.get(id).then(detail => {
      const norm = normalizeScenario(detail);
      setScenarios(prev => prev.map(s => (s.id === id || s.scenario_id === id ? norm : s)));
      setIsBackendConnected(true);
    }).catch(() => {});
  }, []);

  // Scenario operations with synchronous optimistic local updates and async backend persistence
  const createScenario = useCallback((scenarioData) => {
    const newScenario = normalizeScenario({
      ...scenarioData,
      id: scenarioData.id || `SCEN-${Date.now()}`,
      scenario_id: scenarioData.id || `SCEN-${Date.now()}`,
      trains: scenarioData.trains || [],
      isCustom: true,
      createdAt: new Date().toISOString()
    });

    scenarioService.saveScenario(newScenario);
    const updated = scenarioService.getAllScenarios().map(normalizeScenario);
    setScenarios(updated);
    switchScenario(newScenario.id);

    // Asynchronous backend persistence
    scenarioApi.create({
      scenario_id: newScenario.id,
      name: newScenario.name,
      description: newScenario.description || '',
      corridor_name: newScenario.corridor || 'Northern Corridor (NDLS - CNB)'
    }).then(() => {
      setIsBackendConnected(true);
    }).catch(() => {});

    return newScenario;
  }, [switchScenario]);

  const duplicateScenario = useCallback((id) => {
    const dup = scenarioService.duplicateScenario(id);
    if (dup) {
      const normalizedDup = normalizeScenario(dup);
      setScenarios(scenarioService.getAllScenarios().map(normalizeScenario));
      switchScenario(normalizedDup.id);

      // Asynchronous backend persistence
      scenarioApi.duplicate(id).then(() => {
        setIsBackendConnected(true);
      }).catch(() => {});

      return normalizedDup;
    }
    return null;
  }, [switchScenario]);

  const deleteScenario = useCallback((id) => {
    const success = scenarioService.deleteScenario(id);
    if (success) {
      const remaining = scenarioService.getAllScenarios().map(normalizeScenario);
      setScenarios(remaining);
      if (activeScenarioId === id) {
        switchScenario(remaining[0]?.id || DEFAULT_SCENARIOS[0].id);
      }

      // Asynchronous backend persistence
      scenarioApi.delete(id).then(() => {
        setIsBackendConnected(true);
      }).catch(() => {});
    }
    return success;
  }, [activeScenarioId, switchScenario]);

  const resetScenarios = useCallback(() => {
    const defaults = scenarioService.resetToDefaults().map(normalizeScenario);
    setScenarios(defaults);
    switchScenario(defaults[0].id);

    // Asynchronous backend persistence
    scenarioApi.resetToDefaults().then(() => {
      setIsBackendConnected(true);
    }).catch(() => {});
  }, [switchScenario]);

  // Train operations on active scenario
  const addTrain = useCallback((trainData) => {
    if (!activeScenario) return null;
    const scenId = activeScenario.scenario_id || activeScenario.id;
    const newTrain = {
      ...trainData,
      id: trainData.id || `train-${trainData.train_number}-${Date.now()}`,
      status: trainData.status || 'SCHEDULED'
    };
    const updatedTrains = [...(activeScenario.trains || []).filter(t => t.train_number !== newTrain.train_number), newTrain];
    const updatedScenario = { ...activeScenario, trains: updatedTrains };
    scenarioService.saveScenario(updatedScenario);
    setScenarios(scenarioService.getAllScenarios().map(normalizeScenario));

    // Asynchronous backend persistence
    trainApi.create({
      scenario_id: scenId,
      train_number: trainData.train_number,
      train_name: trainData.train_name,
      category: trainData.category || 'Express',
      origin: trainData.origin || 'NDLS',
      destination: trainData.destination || 'CNB',
      priority: trainData.priority || 'Medium',
      departure_time: trainData.departure_time,
      arrival_time: trainData.arrival_time,
      track_section: trainData.track_section || 'SEC-NDLS-GZB-UP',
      direction: trainData.direction || 'UP',
      status: trainData.status || 'SCHEDULED'
    }).then(() => {
      setIsBackendConnected(true);
    }).catch(() => {});

    return newTrain;
  }, [activeScenario]);

  const updateTrain = useCallback((trainData) => {
    if (!activeScenario) return;
    const trainId = trainData.id || trainData.train_number;
    const updatedTrains = (activeScenario.trains || []).map(t =>
      t.id === trainData.id || t.train_number === trainData.train_number ? { ...t, ...trainData } : t
    );
    const updatedScenario = { ...activeScenario, trains: updatedTrains };
    scenarioService.saveScenario(updatedScenario);
    setScenarios(scenarioService.getAllScenarios().map(normalizeScenario));

    // Asynchronous backend persistence
    trainApi.update(trainId, {
      train_name: trainData.train_name,
      category: trainData.category,
      priority: trainData.priority,
      departure_time: trainData.departure_time,
      arrival_time: trainData.arrival_time,
      track_section: trainData.track_section,
      direction: trainData.direction,
      status: trainData.status
    }).then(() => {
      setIsBackendConnected(true);
    }).catch(() => {});
  }, [activeScenario]);

  const deleteTrain = useCallback((trainId) => {
    if (!activeScenario) return;
    const updatedTrains = (activeScenario.trains || []).filter(t => t.id !== trainId && t.train_number !== trainId);
    const updatedScenario = { ...activeScenario, trains: updatedTrains };
    scenarioService.saveScenario(updatedScenario);
    setScenarios(scenarioService.getAllScenarios().map(normalizeScenario));

    // Asynchronous backend persistence
    trainApi.delete(trainId).then(() => {
      setIsBackendConnected(true);
    }).catch(() => {});
  }, [activeScenario]);

  const importTrains = useCallback((newTrains, replaceExisting = false) => {
    if (!activeScenario) return;
    const scenId = activeScenario.scenario_id || activeScenario.id;

    let combined = [];
    if (replaceExisting) {
      combined = [...newTrains];
    } else {
      const existingMap = new Map((activeScenario.trains || []).map(t => [t.train_number, t]));
      newTrains.forEach(t => existingMap.set(t.train_number, t));
      combined = Array.from(existingMap.values());
    }
    const updatedScenario = { ...activeScenario, trains: combined };
    scenarioService.saveScenario(updatedScenario);
    setScenarios(scenarioService.getAllScenarios().map(normalizeScenario));

    // Asynchronous backend persistence
    trainApi.bulkImport(scenId, newTrains, replaceExisting).then(() => {
      setIsBackendConnected(true);
    }).catch(() => {});
  }, [activeScenario]);

  // Draft operations
  const saveDraft = useCallback((draftData) => {
    const saved = normalizeDraft(maintenanceBlockService.saveDraft(draftData));
    const all = maintenanceBlockService.getAllDrafts().map(normalizeDraft);
    setMaintenanceDrafts(all);
    setActiveDraftId(saved.id);

    // Asynchronous backend persistence
    const payload = {
      title: saved.title,
      block_code: saved.block_code,
      corridor_name: saved.corridor_name,
      track_section_id: saved.track_section_id,
      direction: saved.direction,
      maintenance_type: saved.maintenance_type,
      start_time: saved.start_time,
      end_time: saved.end_time,
      requested_duration_minutes: Number(saved.requested_duration_minutes),
      priority: saved.priority,
      preferred_alternative: saved.preferred_alternative || null,
      description: saved.description || null,
      notes: saved.notes || null
    };

    maintenanceApi.create(payload).catch(() => {
      if (saved.id && !String(saved.id).startsWith('draft-')) {
        maintenanceApi.update(saved.id, payload).catch(() => {});
      }
    });

    return saved;
  }, []);

  const deleteDraft = useCallback((id) => {
    const success = maintenanceBlockService.deleteDraft(id);
    if (success) {
      const all = maintenanceBlockService.getAllDrafts().map(normalizeDraft);
      setMaintenanceDrafts(all);
      if (activeDraftId === id) {
        setActiveDraftId(all.length > 0 ? all[0].id : null);
      }
      maintenanceApi.delete(id).catch(() => {});
    }
    return success;
  }, [activeDraftId]);

  const resetDrafts = useCallback(() => {
    const defaults = maintenanceBlockService.resetDrafts().map(normalizeDraft);
    setMaintenanceDrafts(defaults);
    setActiveDraftId(defaults[0]?.id || null);
    setEvaluationResult(null);
    setCandidateWindows(null);
    maintenanceApi.resetToDefaults().catch(() => {});
  }, []);

  // Evaluate scheduling draft: immediate synchronous simulation with async backend verification
  const evaluateCurrentDraft = useCallback((draftToEval) => {
    const targetDraft = draftToEval || activeDraft;
    if (!targetDraft) return null;

    const trains = activeScenario?.trains || [];
    const scenId = activeScenario?.scenario_id || activeScenario?.id || 'SCEN-01';

    // 1. Immediate synchronous calculation
    const evaluation = schedulingPreviewService.evaluateDraft(targetDraft, trains, maintenanceDrafts);
    const candidates = schedulingPreviewService.generateCandidateWindows(targetDraft, trains);

    // Update draft status
    const updatedDraft = {
      ...targetDraft,
      status: evaluation.status,
      lastEvaluatedAt: new Date().toISOString()
    };
    maintenanceBlockService.saveDraft(updatedDraft);
    setMaintenanceDrafts(maintenanceBlockService.getAllDrafts().map(normalizeDraft));

    setEvaluationResult(evaluation);
    setCandidateWindows(candidates);

    // 2. Asynchronous backend evaluation for authoritative server calculation
    const payloadDraft = {
      title: targetDraft.title,
      block_code: targetDraft.block_code,
      corridor_name: targetDraft.corridor_name || 'Northern Corridor (NDLS - CNB)',
      track_section_id: targetDraft.track_section_id,
      direction: targetDraft.direction || 'UP',
      maintenance_type: targetDraft.maintenance_type || 'Ballast Tamping',
      start_time: targetDraft.start_time,
      end_time: targetDraft.end_time,
      requested_duration_minutes: Number(targetDraft.requested_duration_minutes) || 180,
      priority: targetDraft.priority || 'High',
      preferred_alternative: targetDraft.preferred_alternative || null,
      description: targetDraft.description || null,
      notes: targetDraft.notes || null
    };

    Promise.all([
      schedulingApi.evaluate(scenId, payloadDraft),
      schedulingApi.getCandidates(scenId, payloadDraft)
    ]).then(([backendEval, backendCand]) => {
      if (backendEval && backendEval.status) {
        setEvaluationResult(backendEval);
      }
      if (backendCand && Array.isArray(backendCand.candidates)) {
        setCandidateWindows(backendCand.candidates);
      }
      setIsBackendConnected(true);
    }).catch(() => {});

    return { evaluation, candidates };
  }, [activeDraft, activeScenario, maintenanceDrafts]);

  // Initial evaluation on load
  useEffect(() => {
    if (activeDraft && !evaluationResult) {
      evaluateCurrentDraft(activeDraft);
    }
  }, [activeDraft, evaluateCurrentDraft, evaluationResult]);

  const contextValue = {
    scenarios,
    activeScenarioId,
    activeScenario,
    switchScenario,
    createScenario,
    duplicateScenario,
    deleteScenario,
    resetScenarios,
    addTrain,
    updateTrain,
    deleteTrain,
    importTrains,
    maintenanceDrafts,
    activeDraftId,
    activeDraft,
    setActiveDraftId,
    saveDraft,
    deleteDraft,
    resetDrafts,
    evaluationResult,
    candidateWindows,
    evaluateCurrentDraft,
    isBackendConnected,
    isLoading,
    backendError,
    refreshFromBackend
  };

  return (
    <ScenarioContext.Provider value={contextValue}>
      {children}
    </ScenarioContext.Provider>
  );
}

export function useScenario() {
  const context = useContext(ScenarioContext);
  if (!context) {
    return {
      scenarios: DEFAULT_SCENARIOS,
      activeScenarioId: DEFAULT_SCENARIOS[0].id,
      activeScenario: DEFAULT_SCENARIOS[0],
      switchScenario: () => {},
      createScenario: () => {},
      duplicateScenario: () => {},
      deleteScenario: () => false,
      resetScenarios: () => {},
      addTrain: () => {},
      updateTrain: () => {},
      deleteTrain: () => {},
      importTrains: () => {},
      maintenanceDrafts: DEFAULT_DRAFTS,
      activeDraftId: DEFAULT_DRAFTS[0]?.id || null,
      activeDraft: DEFAULT_DRAFTS[0] || null,
      setActiveDraftId: () => {},
      saveDraft: () => {},
      deleteDraft: () => false,
      resetDrafts: () => {},
      evaluationResult: null,
      candidateWindows: null,
      evaluateCurrentDraft: () => null,
      isBackendConnected: false,
      isLoading: false,
      backendError: null,
      refreshFromBackend: () => {}
    };
  }
  return context;
}
