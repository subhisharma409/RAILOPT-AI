import { timeToMinutes } from './timeUtils';

const VALID_CATEGORIES = ['Express', 'Passenger', 'Freight', 'Special'];
const VALID_PRIORITIES = ['High', 'Medium', 'Low'];
const VALID_DIRECTIONS = ['UP', 'DN'];

/**
 * Validates and parses scenario JSON text.
 * @param {string} jsonText
 * @returns {{ validScenario: object|null, errors: Array<string>, warnings: Array<string> }}
 */
export function parseScenarioFromJson(jsonText) {
  const errors = [];
  const warnings = [];

  if (!jsonText || typeof jsonText !== 'string' || !jsonText.trim()) {
    return { validScenario: null, errors: ['JSON content is empty'], warnings };
  }

  let data;
  try {
    data = JSON.parse(jsonText);
  } catch (err) {
    return { validScenario: null, errors: [`JSON Parse Error: ${err.message}`], warnings };
  }

  if (typeof data !== 'object' || data === null || Array.isArray(data)) {
    return { validScenario: null, errors: ['Scenario JSON must be an object'], warnings };
  }

  if (!data.name || typeof data.name !== 'string') {
    errors.push('Scenario must have a valid string "name"');
  }

  if (!Array.isArray(data.trains)) {
    errors.push('Scenario must contain a "trains" array');
    return { validScenario: null, errors, warnings };
  }

  const seenTrainNumbers = new Set();
  const validTrains = [];

  data.trains.forEach((t, idx) => {
    const itemNum = idx + 1;
    if (!t.train_number) {
      errors.push(`Train #${itemNum}: Missing train_number`);
      return;
    }

    if (seenTrainNumbers.has(t.train_number)) {
      errors.push(`Train #${itemNum}: Duplicate train_number '${t.train_number}'`);
      return;
    }

    if (!t.train_name) {
      errors.push(`Train ${t.train_number}: Missing train_name`);
      return;
    }

    if (!t.departure_time || timeToMinutes(t.departure_time) === null) {
      errors.push(`Train ${t.train_number}: Invalid departure_time '${t.departure_time}'`);
      return;
    }

    if (!t.arrival_time || timeToMinutes(t.arrival_time) === null) {
      errors.push(`Train ${t.train_number}: Invalid arrival_time '${t.arrival_time}'`);
      return;
    }

    const normCat = VALID_CATEGORIES.find(c => c.toLowerCase() === String(t.category).toLowerCase()) || 'Express';
    const normPri = VALID_PRIORITIES.find(p => p.toLowerCase() === String(t.priority).toLowerCase()) || 'Medium';
    const normDir = VALID_DIRECTIONS.includes(String(t.direction).toUpperCase()) ? String(t.direction).toUpperCase() : 'UP';

    seenTrainNumbers.add(t.train_number);

    validTrains.push({
      id: t.id || `train-${t.train_number}-${Date.now()}-${idx}`,
      train_number: String(t.train_number),
      train_name: String(t.train_name),
      category: normCat,
      origin: t.origin || 'NDLS',
      destination: t.destination || 'CNB',
      priority: normPri,
      departure_time: t.departure_time,
      arrival_time: t.arrival_time,
      track_section: t.track_section || 'SEC-NDLS-GZB-UP',
      direction: normDir,
      status: t.status || 'SCHEDULED'
    });
  });

  if (errors.length > 0) {
    return { validScenario: null, errors, warnings };
  }

  const validScenario = {
    id: data.id || `SCEN-${Date.now()}`,
    name: data.name,
    description: data.description || 'Custom imported scenario',
    corridor: data.corridor || 'Northern Corridor (NDLS - CNB)',
    isCustom: true,
    createdAt: data.createdAt || new Date().toISOString(),
    trains: validTrains
  };

  return { validScenario, errors, warnings };
}

/**
 * Serializes a full scenario object to pretty JSON.
 * @param {object} scenario
 * @returns {string}
 */
export function exportScenarioToJson(scenario) {
  if (!scenario) return '{}';
  const cleanScenario = {
    id: scenario.id,
    name: scenario.name,
    description: scenario.description,
    corridor: scenario.corridor,
    createdAt: scenario.createdAt,
    trainCount: scenario.trains ? scenario.trains.length : 0,
    trains: scenario.trains || []
  };
  return JSON.stringify(cleanScenario, null, 2);
}
