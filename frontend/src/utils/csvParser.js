import { timeToMinutes } from './timeUtils';

const REQUIRED_HEADERS = [
  'train_number',
  'train_name',
  'category',
  'origin',
  'destination',
  'priority',
  'departure_time',
  'arrival_time',
  'track_section',
  'direction'
];

const VALID_CATEGORIES = ['Express', 'Passenger', 'Freight', 'Special'];
const VALID_PRIORITIES = ['High', 'Medium', 'Low'];
const VALID_DIRECTIONS = ['UP', 'DN'];

/**
 * Parses CSV text into train records with full validation.
 * @param {string} csvText
 * @returns {{ validTrains: Array, errors: Array<{row: number, message: string}>, warnings: Array<string> }}
 */
export function parseTrainsFromCsv(csvText) {
  const errors = [];
  const warnings = [];
  const validTrains = [];

  if (!csvText || typeof csvText !== 'string' || !csvText.trim()) {
    return { validTrains, errors: [{ row: 0, message: 'CSV file is empty' }], warnings };
  }

  const lines = csvText.trim().split(/\r?\n/).filter(line => line.trim().length > 0);
  if (lines.length < 2) {
    return { validTrains, errors: [{ row: 0, message: 'CSV must contain a header row and at least one data row' }], warnings };
  }

  const rawHeaders = lines[0].split(',').map(h => h.trim().toLowerCase().replace(/['"]/g, ''));
  const headerMap = {};
  rawHeaders.forEach((h, idx) => {
    headerMap[h] = idx;
  });

  const missingHeaders = REQUIRED_HEADERS.filter(req => headerMap[req] === undefined);
  if (missingHeaders.length > 0) {
    return {
      validTrains,
      errors: [{ row: 1, message: `Missing required column headers: ${missingHeaders.join(', ')}` }],
      warnings
    };
  }

  const seenTrainNumbers = new Set();

  for (let i = 1; i < lines.length; i++) {
    const rowNum = i + 1;
    const line = lines[i];
    // Simple CSV row parser (handles standard commas and quotes)
    const cols = [];
    let cur = '';
    let inQuotes = false;
    for (let c = 0; c < line.length; c++) {
      const char = line[c];
      if (char === '"') {
        inQuotes = !inQuotes;
      } else if (char === ',' && !inQuotes) {
        cols.push(cur.trim());
        cur = '';
      } else {
        cur += char;
      }
    }
    cols.push(cur.trim());

    const getVal = (colName) => {
      const idx = headerMap[colName];
      const val = cols[idx];
      return val !== undefined ? val.replace(/^"|"$/g, '').trim() : '';
    };

    const trainNumber = getVal('train_number');
    const trainName = getVal('train_name');
    const category = getVal('category');
    const origin = getVal('origin');
    const destination = getVal('destination');
    const priority = getVal('priority');
    const departureTime = getVal('departure_time');
    const arrivalTime = getVal('arrival_time');
    const trackSection = getVal('track_section');
    const direction = getVal('direction').toUpperCase();

    // Validation checks
    if (!trainNumber) {
      errors.push({ row: rowNum, message: 'Missing train_number' });
      continue;
    }

    if (seenTrainNumbers.has(trainNumber)) {
      errors.push({ row: rowNum, message: `Duplicate train_number '${trainNumber}' in timetable` });
      continue;
    }

    if (!trainName) {
      errors.push({ row: rowNum, message: `Train ${trainNumber} is missing train_name` });
      continue;
    }

    const normCategory = VALID_CATEGORIES.find(c => c.toLowerCase() === category.toLowerCase());
    if (!normCategory) {
      errors.push({
        row: rowNum,
        message: `Train ${trainNumber} invalid category '${category}'. Must be one of: ${VALID_CATEGORIES.join(', ')}`
      });
      continue;
    }

    const normPriority = VALID_PRIORITIES.find(p => p.toLowerCase() === priority.toLowerCase());
    if (!normPriority) {
      errors.push({
        row: rowNum,
        message: `Train ${trainNumber} invalid priority '${priority}'. Must be one of: ${VALID_PRIORITIES.join(', ')}`
      });
      continue;
    }

    if (!VALID_DIRECTIONS.includes(direction)) {
      errors.push({
        row: rowNum,
        message: `Train ${trainNumber} invalid direction '${direction}'. Must be 'UP' or 'DN'`
      });
      continue;
    }

    if (timeToMinutes(departureTime) === null) {
      errors.push({
        row: rowNum,
        message: `Train ${trainNumber} invalid departure_time '${departureTime}'. Must be HH:MM in 24h format`
      });
      continue;
    }

    if (timeToMinutes(arrivalTime) === null) {
      errors.push({
        row: rowNum,
        message: `Train ${trainNumber} invalid arrival_time '${arrivalTime}'. Must be HH:MM in 24h format`
      });
      continue;
    }

    if (!trackSection) {
      warnings.push(`Row ${rowNum}: Train ${trainNumber} has no track_section assigned; default assigned`);
    }

    seenTrainNumbers.add(trainNumber);

    validTrains.push({
      id: `train-${trainNumber}-${Date.now()}-${Math.floor(Math.random() * 1000)}`,
      train_number: trainNumber,
      train_name: trainName,
      category: normCategory,
      origin: origin || 'NDLS',
      destination: destination || 'CNB',
      priority: normPriority,
      departure_time: departureTime,
      arrival_time: arrivalTime,
      track_section: trackSection || 'SEC-NDLS-GZB-UP',
      direction: direction || 'UP',
      status: 'SCHEDULED'
    });
  }

  return { validTrains, errors, warnings };
}

/**
 * Serializes an array of train objects to CSV string.
 * @param {Array} trains
 * @returns {string}
 */
export function exportTrainsToCsv(trains) {
  if (!trains || !trains.length) {
    return REQUIRED_HEADERS.join(',') + '\n';
  }

  const headerRow = REQUIRED_HEADERS.join(',');
  const rows = trains.map(t => {
    return [
      `"${t.train_number || ''}"`,
      `"${(t.train_name || '').replace(/"/g, '""')}"`,
      `"${t.category || 'Express'}"`,
      `"${t.origin || 'NDLS'}"`,
      `"${t.destination || 'CNB'}"`,
      `"${t.priority || 'Medium'}"`,
      `"${t.departure_time || '00:00'}"`,
      `"${t.arrival_time || '01:00'}"`,
      `"${t.track_section || 'SEC-NDLS-GZB-UP'}"`,
      `"${t.direction || 'UP'}"`
    ].join(',');
  });

  return [headerRow, ...rows].join('\n');
}
