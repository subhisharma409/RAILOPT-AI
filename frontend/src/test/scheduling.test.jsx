import { describe, it, expect } from 'vitest';
import {
  timeToMinutes,
  minutesToTime,
  calculateDurationMinutes,
  isIntervalOverlapping,
  formatDuration
} from '../utils/timeUtils';
import { schedulingPreviewService } from '../services/schedulingPreviewService';

describe('Time and Interval Calculation Utilities', () => {
  it('converts HH:MM to minutes correctly', () => {
    expect(timeToMinutes('00:00')).toBe(0);
    expect(timeToMinutes('01:30')).toBe(90);
    expect(timeToMinutes('12:00')).toBe(720);
    expect(timeToMinutes('23:59')).toBe(1439);
    expect(timeToMinutes('invalid')).toBeNull();
  });

  it('converts minutes back to HH:MM correctly', () => {
    expect(minutesToTime(0)).toBe('00:00');
    expect(minutesToTime(90)).toBe('01:30');
    expect(minutesToTime(720)).toBe('12:00');
    expect(minutesToTime(1440)).toBe('00:00');
  });

  it('calculates duration for same-day intervals', () => {
    expect(calculateDurationMinutes('06:00', '10:30')).toBe(270);
    expect(calculateDurationMinutes('12:00', '14:15')).toBe(135);
  });

  it('calculates duration for overnight intervals crossing midnight', () => {
    // 22:30 to 02:00 = 90 min (to midnight) + 120 min = 210 min
    expect(calculateDurationMinutes('22:30', '02:00')).toBe(210);
    expect(calculateDurationMinutes('23:00', '01:00')).toBe(120);
  });

  it('detects standard non-wrapping interval overlaps', () => {
    // Overlapping: [06:00, 10:00) and [08:00, 12:00)
    expect(isIntervalOverlapping('06:00', '10:00', '08:00', '12:00')).toBe(true);
    // Non-overlapping: [06:00, 08:00) and [08:00, 10:00)
    expect(isIntervalOverlapping('06:00', '08:00', '08:00', '10:00')).toBe(false);
    // Completely disjoint: [01:00, 03:00) and [05:00, 07:00)
    expect(isIntervalOverlapping('01:00', '03:00', '05:00', '07:00')).toBe(false);
  });

  it('detects overnight interval overlaps correctly', () => {
    // A: 22:00 to 02:00 (overnight)
    // B: 01:00 to 04:00 (overlaps from 01:00 to 02:00)
    expect(isIntervalOverlapping('22:00', '02:00', '01:00', '04:00')).toBe(true);

    // A: 22:00 to 02:00 (overnight)
    // C: 23:00 to 23:45 (inside the first segment)
    expect(isIntervalOverlapping('22:00', '02:00', '23:00', '23:45')).toBe(true);

    // A: 22:00 to 02:00 (overnight)
    // D: 03:00 to 05:00 (completely outside)
    expect(isIntervalOverlapping('22:00', '02:00', '03:00', '05:00')).toBe(false);
  });

  it('formats duration strings', () => {
    expect(formatDuration(180)).toBe('3h');
    expect(formatDuration(210)).toBe('3h 30m');
    expect(formatDuration(45)).toBe('45m');
  });
});

describe('schedulingPreviewService Conflict Simulation', () => {
  const sampleTrains = [
    {
      id: 't-1',
      train_number: '12001',
      train_name: 'Shatabdi Express',
      priority: 'High',
      departure_time: '06:00',
      arrival_time: '10:30',
      track_section: 'SEC-NDLS-GZB-UP'
    },
    {
      id: 't-2',
      train_number: 'FR-801',
      train_name: 'Freight Carrier',
      priority: 'Low',
      departure_time: '01:30',
      arrival_time: '05:30',
      track_section: 'SEC-NDLS-GZB-UP'
    }
  ];

  it('detects high-priority conflict and applies appropriate penalty', () => {
    const draft = {
      id: 'd-1',
      track_section_id: 'SEC-NDLS-GZB-UP',
      start_time: '07:00',
      end_time: '09:00'
    };

    const evaluation = schedulingPreviewService.evaluateDraft(draft, sampleTrains);
    expect(evaluation.status).toBe('CONFLICT_DETECTED');
    expect(evaluation.impactedTrains.length).toBe(1);
    expect(evaluation.impactedTrains[0].train_number).toBe('12001');
    expect(evaluation.impactedTrains[0].conflictSeverity).toBe('HIGH');
    expect(evaluation.totalDelayMinutes).toBe(45);
    expect(evaluation.feasibilityScore).toBeLessThan(100);
    expect(evaluation.disclaimer).toContain('SIMULATED SCHEDULING PREVIEW');
  });

  it('evaluates feasible candidate window with zero conflicts', () => {
    const draft = {
      id: 'd-2',
      track_section_id: 'SEC-NDLS-GZB-UP',
      start_time: '11:00',
      end_time: '14:00'
    };

    const evaluation = schedulingPreviewService.evaluateDraft(draft, sampleTrains);
    expect(evaluation.status).toBe('FEASIBLE_CANDIDATE');
    expect(evaluation.impactedTrains.length).toBe(0);
    expect(evaluation.totalDelayMinutes).toBe(0);
    expect(evaluation.feasibilityScore).toBe(100);
  });

  it('generates 3 candidate windows with comparative scoring', () => {
    const draft = {
      id: 'd-3',
      track_section_id: 'SEC-NDLS-GZB-UP',
      start_time: '07:00',
      end_time: '09:00'
    };

    const result = schedulingPreviewService.generateCandidateWindows(draft, sampleTrains);
    expect(result.candidates.length).toBe(3);
    const candidateIds = result.candidates.map(c => c.id);
    expect(candidateIds).toContain('CANDIDATE-A');
    expect(candidateIds).toContain('CANDIDATE-B');
    expect(candidateIds).toContain('CANDIDATE-C');
    expect(result.disclaimer).toContain('SIMULATED SCHEDULING PREVIEW');
  });
});
