/**
 * Time manipulation and interval calculation utilities.
 * Handles UTC times, 24-hour minute representations, and overnight interval overlaps.
 */

/**
 * Converts "HH:MM" string to minutes from start of day (0 to 1439).
 * Returns null if invalid format.
 */
export function timeToMinutes(timeStr) {
  if (!timeStr || typeof timeStr !== 'string') return null;
  const match = timeStr.trim().match(/^([0-1]?[0-9]|2[0-3]):([0-5][0-9])$/);
  if (!match) return null;
  const hours = parseInt(match[1], 10);
  const minutes = parseInt(match[2], 10);
  return hours * 60 + minutes;
}

/**
 * Converts minutes (0 to 1439 or beyond) to "HH:MM" 24h format.
 */
export function minutesToTime(totalMinutes) {
  if (totalMinutes === null || totalMinutes === undefined || isNaN(totalMinutes)) return '00:00';
  let normalized = Math.floor(totalMinutes) % 1440;
  if (normalized < 0) normalized += 1440;
  const hours = Math.floor(normalized / 60);
  const minutes = normalized % 60;
  return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`;
}

/**
 * Calculates duration in minutes between start and end times.
 * Correctly accounts for overnight windows (e.g. 22:30 to 02:00 = 210 mins).
 */
export function calculateDurationMinutes(startTimeStr, endTimeStr) {
  const startMin = timeToMinutes(startTimeStr);
  const endMin = timeToMinutes(endTimeStr);
  if (startMin === null || endMin === null) return 0;

  if (endMin >= startMin) {
    return endMin - startMin;
  }
  // Overnight interval (e.g., 22:00 to 02:00 -> (1440 - 1320) + 120 = 240 mins)
  return (1440 - startMin) + endMin;
}

/**
 * Formats duration in minutes into a human-readable string (e.g. "3h 30m" or "45m").
 */
export function formatDuration(durationMinutes) {
  if (!durationMinutes || durationMinutes <= 0) return '0m';
  const hours = Math.floor(durationMinutes / 60);
  const mins = durationMinutes % 60;
  if (hours > 0 && mins > 0) return `${hours}h ${mins}m`;
  if (hours > 0) return `${hours}h`;
  return `${mins}m`;
}

/**
 * Decomposes an interval (start, end) into 1 or 2 standard [minStart, minEnd] intervals.
 * Handles overnight wrapping.
 */
function getIntervalSegments(startMin, endMin) {
  if (startMin <= endMin) {
    return [[startMin, endMin]];
  }
  // Overnight: wraps from start to midnight (1440), and midnight (0) to end
  return [
    [startMin, 1440],
    [0, endMin],
  ];
}

/**
 * Checks if two time intervals overlap.
 * Correctly supports overnight wrapping intervals.
 * Intervals are treated as half-open: [start, end).
 */
export function isIntervalOverlapping(startAStr, endAStr, startBStr, endBStr) {
  const startA = timeToMinutes(startAStr);
  const endA = timeToMinutes(endAStr);
  const startB = timeToMinutes(startBStr);
  const endB = timeToMinutes(endBStr);

  if (startA === null || endA === null || startB === null || endB === null) {
    return false;
  }

  // Handle zero-length intervals
  if (startA === endA || startB === endB) {
    return false;
  }

  const segmentsA = getIntervalSegments(startA, endA);
  const segmentsB = getIntervalSegments(startB, endB);

  for (const [a1, a2] of segmentsA) {
    for (const [b1, b2] of segmentsB) {
      // Standard non-wrapping interval overlap check: a1 < b2 && b1 < a2
      if (a1 < b2 && b1 < a2) {
        return true;
      }
    }
  }

  return false;
}

/**
 * Checks if a specific timestamp point (in minutes or HH:MM) falls within an interval.
 */
export function isTimeInInterval(pointTimeStr, startIntervalStr, endIntervalStr) {
  const pt = typeof pointTimeStr === 'number' ? pointTimeStr : timeToMinutes(pointTimeStr);
  const start = timeToMinutes(startIntervalStr);
  const end = timeToMinutes(endIntervalStr);

  if (pt === null || start === null || end === null) return false;

  const segments = getIntervalSegments(start, end);
  for (const [s1, s2] of segments) {
    if (pt >= s1 && pt < s2) return true;
  }
  return false;
}
