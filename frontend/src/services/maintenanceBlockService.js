import { timeToMinutes, calculateDurationMinutes } from '../utils/timeUtils';

export const BLOCK_STATUSES = {
  DRAFT: 'DRAFT',
  VALIDATION_ERROR: 'VALIDATION_ERROR',
  FEASIBLE_CANDIDATE: 'FEASIBLE_CANDIDATE',
  CONFLICT_DETECTED: 'CONFLICT_DETECTED',
  REQUIRES_REVIEW: 'REQUIRES_REVIEW'
};

export const MAINTENANCE_TYPES = [
  'Track Renewal',
  'Ballast Tamping',
  'OHE Maintenance',
  'Bridge Inspection',
  'Turnout Replacement',
  'Rail Grinding',
  'Signaling Upgrade'
];

export const PRIORITIES = ['High', 'Medium', 'Low'];

const DRAFTS_STORAGE_KEY = 'RAILOPT_MAINTENANCE_DRAFTS_V2';

export const DEFAULT_DRAFTS = [
  {
    id: 'DRAFT-BLK-001',
    block_code: 'BLK-NDLS-GZB-01',
    title: 'GZB Track Tamping & Alignment',
    corridor_name: 'Northern Corridor (NDLS - CNB)',
    track_section_id: 'SEC-NDLS-GZB-UP',
    direction: 'UP',
    maintenance_type: 'Ballast Tamping',
    start_time: '01:00',
    end_time: '04:00',
    requested_duration_minutes: 180,
    priority: 'High',
    preferred_alternative: 'LOOP-GZB-01',
    description: 'Scheduled deep ballast tamping on UP line between km 12.0 and 18.5',
    notes: 'Requires OHE power cutoff coordination',
    status: BLOCK_STATUSES.DRAFT,
    createdAt: '2026-11-20T10:00:00Z'
  },
  {
    id: 'DRAFT-BLK-002',
    block_code: 'BLK-GZB-CNB-02',
    title: 'OHE Mast Inspection Aligarh',
    corridor_name: 'Northern Corridor (NDLS - CNB)',
    track_section_id: 'SEC-GZB-CNB-DN',
    direction: 'DN',
    maintenance_type: 'OHE Maintenance',
    start_time: '12:00',
    end_time: '14:30',
    requested_duration_minutes: 150,
    priority: 'Medium',
    preferred_alternative: 'LOOP-ALJN-02',
    description: 'Cantilever assembly inspection and contact wire wear measurement',
    notes: 'Tower wagon required',
    status: BLOCK_STATUSES.DRAFT,
    createdAt: '2026-11-22T14:30:00Z'
  }
];

export const maintenanceBlockService = {
  /**
   * Validates draft fields and returns errors.
   */
  validateDraft(draft) {
    const errors = [];

    if (!draft.title || !draft.title.trim()) {
      errors.push('Block title is required');
    }

    if (!draft.track_section_id) {
      errors.push('Track section must be selected');
    }

    if (!draft.start_time || timeToMinutes(draft.start_time) === null) {
      errors.push('Invalid start time format (HH:MM 24h required)');
    }

    if (!draft.end_time || timeToMinutes(draft.end_time) === null) {
      errors.push('Invalid end time format (HH:MM 24h required)');
    }

    const duration = calculateDurationMinutes(draft.start_time, draft.end_time);
    if (duration <= 0) {
      errors.push('Duration between start and end time must be greater than zero');
    }

    if (draft.requested_duration_minutes && draft.requested_duration_minutes > duration) {
      errors.push(`Requested duration (${draft.requested_duration_minutes}m) exceeds available window (${duration}m)`);
    }

    return errors;
  },

  getAllDrafts() {
    try {
      const stored = localStorage.getItem(DRAFTS_STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored);
        if (Array.isArray(parsed) && parsed.length > 0) {
          return parsed;
        }
      }
    } catch (e) {
      console.warn('[maintenanceBlockService] Error reading localStorage drafts', e);
    }
    this.saveAllDrafts(DEFAULT_DRAFTS);
    return JSON.parse(JSON.stringify(DEFAULT_DRAFTS));
  },

  saveAllDrafts(drafts) {
    try {
      localStorage.setItem(DRAFTS_STORAGE_KEY, JSON.stringify(drafts));
    } catch (e) {
      console.error('[maintenanceBlockService] Error saving drafts', e);
    }
  },

  saveDraft(draft) {
    const drafts = this.getAllDrafts();
    const validationErrors = this.validateDraft(draft);
    const updatedDraft = {
      ...draft,
      id: draft.id || `DRAFT-${Date.now()}`,
      block_code: draft.block_code || `BLK-${Date.now().toString().slice(-4)}`,
      status: validationErrors.length > 0 ? BLOCK_STATUSES.VALIDATION_ERROR : (draft.status || BLOCK_STATUSES.DRAFT),
      validationErrors,
      updatedAt: new Date().toISOString()
    };

    const idx = drafts.findIndex(d => d.id === updatedDraft.id);
    if (idx >= 0) {
      drafts[idx] = updatedDraft;
    } else {
      drafts.push(updatedDraft);
    }

    this.saveAllDrafts(drafts);
    return updatedDraft;
  },

  deleteDraft(id) {
    let drafts = this.getAllDrafts();
    drafts = drafts.filter(d => d.id !== id);
    this.saveAllDrafts(drafts);
    return true;
  },

  resetDrafts() {
    this.saveAllDrafts(DEFAULT_DRAFTS);
    return JSON.parse(JSON.stringify(DEFAULT_DRAFTS));
  }
};
