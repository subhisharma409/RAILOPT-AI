import { isIntervalOverlapping, calculateDurationMinutes, timeToMinutes, minutesToTime } from '../utils/timeUtils';
import { BLOCK_STATUSES } from './maintenanceBlockService';

export const SAFETY_DISCLAIMER = 'SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION';

export const schedulingPreviewService = {
  /**
   * Evaluates a maintenance block against timetable trains and existing drafts on the section.
   */
  evaluateDraft(draft, trains = [], otherDrafts = []) {
    if (!draft || !draft.start_time || !draft.end_time || !draft.track_section_id) {
      return {
        status: BLOCK_STATUSES.VALIDATION_ERROR,
        conflicts: [],
        impactedTrains: [],
        draftCollisions: [],
        totalDelayMinutes: 0,
        feasibilityScore: 0,
        summary: 'Incomplete block draft parameters',
        disclaimer: SAFETY_DISCLAIMER
      };
    }

    const sectionTrains = trains.filter(t => t.track_section === draft.track_section_id);

    // Find conflicting trains
    const impactedTrains = [];
    let totalDelayMinutes = 0;

    sectionTrains.forEach(train => {
      const overlaps = isIntervalOverlapping(
        train.departure_time,
        train.arrival_time,
        draft.start_time,
        draft.end_time
      );

      if (overlaps) {
        // Calculate estimated delay impact based on priority
        let delayMin = 20;
        if (train.priority === 'High') {
          delayMin = 45;
        } else if (train.priority === 'Medium') {
          delayMin = 30;
        } else {
          delayMin = 15;
        }

        totalDelayMinutes += delayMin;

        impactedTrains.push({
          ...train,
          estimatedDelayMinutes: delayMin,
          regulationAction: train.priority === 'High' ? 'Reroute / Priority Pathing' : 'Loop Siding Regulation',
          conflictSeverity: train.priority === 'High' ? 'HIGH' : (train.priority === 'Medium' ? 'MEDIUM' : 'LOW')
        });
      }
    });

    // Check overlaps with other maintenance blocks on the same section
    const otherSectionDrafts = (otherDrafts || []).filter(
      d => d.id !== draft.id && d.track_section_id === draft.track_section_id
    );

    const draftCollisions = [];
    otherSectionDrafts.forEach(od => {
      if (od.start_time && od.end_time) {
        const overlaps = isIntervalOverlapping(
          od.start_time,
          od.end_time,
          draft.start_time,
          draft.end_time
        );
        if (overlaps) {
          draftCollisions.push({
            block_code: od.block_code || od.id,
            title: od.title,
            start_time: od.start_time,
            end_time: od.end_time
          });
        }
      }
    });

    // Determine status and score
    let status = BLOCK_STATUSES.FEASIBLE_CANDIDATE;
    let feasibilityScore = 100;

    if (draftCollisions.length > 0) {
      status = BLOCK_STATUSES.CONFLICT_DETECTED;
      feasibilityScore -= 50;
    }

    const highPriorityConflicts = impactedTrains.filter(t => t.priority === 'High').length;
    if (highPriorityConflicts > 0) {
      status = BLOCK_STATUSES.CONFLICT_DETECTED;
      feasibilityScore -= highPriorityConflicts * 25;
    } else if (impactedTrains.length > 0) {
      status = BLOCK_STATUSES.REQUIRES_REVIEW;
      feasibilityScore -= impactedTrains.length * 10;
    }

    feasibilityScore = Math.max(0, Math.min(100, feasibilityScore));

    let summary = '';
    if (draftCollisions.length > 0) {
      summary = `Direct collision with ${draftCollisions.length} active maintenance block(s) on same section.`;
    } else if (highPriorityConflicts > 0) {
      summary = `Severe conflict: Intersects ${highPriorityConflicts} High Priority express train(s). Delay penalty: ${totalDelayMinutes}m.`;
    } else if (impactedTrains.length > 0) {
      summary = `Requires review: Overlaps ${impactedTrains.length} train(s) manageable via loop-line regulation.`;
    } else {
      summary = 'Feasible window: Zero train conflicts detected on selected section.';
    }

    return {
      status,
      feasibilityScore,
      totalDelayMinutes,
      impactedTrains,
      draftCollisions,
      summary,
      disclaimer: SAFETY_DISCLAIMER
    };
  },

  /**
   * Generates and evaluates three candidate windows (A, B, C) for comparison.
   * - Candidate A: The requested draft window.
   * - Candidate B: Low-density nocturnal corridor window (e.g. 01:30 - 04:30 or shifted).
   * - Candidate C: Off-peak afternoon window (e.g. 12:00 - 15:00 or shifted).
   */
  generateCandidateWindows(draft, trains = []) {
    const duration = calculateDurationMinutes(draft.start_time || '01:00', draft.end_time || '04:00') || 180;

    // Candidate A: Requested
    const candA = {
      id: 'CANDIDATE-A',
      name: 'Candidate A (Requested Slot)',
      startTime: draft.start_time || '02:00',
      endTime: draft.end_time || '05:00',
      durationMinutes: duration,
      evaluation: this.evaluateDraft({ ...draft, start_time: draft.start_time || '02:00', end_time: draft.end_time || '05:00' }, trains)
    };

    // Candidate B: Low Density Night Window (01:15 to 01:15 + duration)
    const bStartMin = 75; // 01:15
    const bEndMin = (bStartMin + duration) % 1440;
    const bStart = minutesToTime(bStartMin);
    const bEnd = minutesToTime(bEndMin);
    const candB = {
      id: 'CANDIDATE-B',
      name: 'Candidate B (Optimal Night Window)',
      startTime: bStart,
      endTime: bEnd,
      durationMinutes: duration,
      evaluation: this.evaluateDraft({ ...draft, start_time: bStart, end_time: bEnd }, trains)
    };

    // Candidate C: Midday Post-Peak Window (12:30 to 12:30 + duration)
    const cStartMin = 750; // 12:30
    const cEndMin = (cStartMin + duration) % 1440;
    const cStart = minutesToTime(cStartMin);
    const cEnd = minutesToTime(cEndMin);
    const candC = {
      id: 'CANDIDATE-C',
      name: 'Candidate C (Midday Post-Peak)',
      startTime: cStart,
      endTime: cEnd,
      durationMinutes: duration,
      evaluation: this.evaluateDraft({ ...draft, start_time: cStart, end_time: cEnd }, trains)
    };

    // Determine candidate recommendations
    const candidates = [candA, candB, candC].map(cand => {
      const score = cand.evaluation.feasibilityScore;
      let badge = 'ALTERNATIVE';
      let rationale = '';

      if (score >= 90) {
        badge = 'RECOMMENDED';
        rationale = 'Minimal delay penalty; zero high-priority passenger interference. Ideal maintenance window.';
      } else if (score >= 60) {
        badge = 'FEASIBLE WITH REGULATION';
        rationale = 'Minor freight or passenger holding required on loop lines. Feasible with station master concurrence.';
      } else {
        badge = 'HIGH CONFLICT';
        rationale = 'Disrupts scheduled high-priority corridor express services. High cumulative delay risk.';
      }

      return {
        ...cand,
        badge,
        rationale
      };
    });

    // Sort to highlight the highest scoring candidate first
    candidates.sort((x, y) => y.evaluation.feasibilityScore - x.evaluation.feasibilityScore);
    if (candidates[0].evaluation.feasibilityScore > candidates[1].evaluation.feasibilityScore) {
      candidates[0].isBestChoice = true;
    }

    return {
      candidates,
      disclaimer: SAFETY_DISCLAIMER
    };
  }
};
