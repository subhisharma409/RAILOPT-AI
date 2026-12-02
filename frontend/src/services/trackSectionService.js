/**
 * Track sections and corridor topology service.
 * Standardizes corridor sections, loop lines, and stations for NDLS - CNB corridor.
 */

export const TRACK_SECTIONS = [
  {
    id: 'SEC-NDLS-GZB-UP',
    name: 'New Delhi - Ghaziabad Up Main',
    code: 'NDLS-GZB-UP',
    origin: 'NDLS',
    destination: 'GZB',
    direction: 'UP',
    lengthKm: 25.4,
    speedLimitKmph: 130,
    hasOhe: true,
    electrificationStatus: '25kV AC',
    loopLinesAvailable: ['LOOP-GZB-01', 'LOOP-GZB-02'],
    maxAxleLoadTonnes: 22.82
  },
  {
    id: 'SEC-NDLS-GZB-DN',
    name: 'Ghaziabad - New Delhi Down Main',
    code: 'NDLS-GZB-DN',
    origin: 'GZB',
    destination: 'NDLS',
    direction: 'DN',
    lengthKm: 25.4,
    speedLimitKmph: 130,
    hasOhe: true,
    electrificationStatus: '25kV AC',
    loopLinesAvailable: ['LOOP-NDLS-01'],
    maxAxleLoadTonnes: 22.82
  },
  {
    id: 'SEC-GZB-CNB-UP',
    name: 'Ghaziabad - Kanpur Up Main',
    code: 'GZB-CNB-UP',
    origin: 'GZB',
    destination: 'CNB',
    direction: 'UP',
    lengthKm: 412.0,
    speedLimitKmph: 160,
    hasOhe: true,
    electrificationStatus: '25kV AC',
    loopLinesAvailable: ['LOOP-ALJN-01', 'LOOP-TDL-01', 'LOOP-CNB-01'],
    maxAxleLoadTonnes: 25.0
  },
  {
    id: 'SEC-GZB-CNB-DN',
    name: 'Kanpur - Ghaziabad Down Main',
    code: 'GZB-CNB-DN',
    origin: 'CNB',
    destination: 'GZB',
    direction: 'DN',
    lengthKm: 412.0,
    speedLimitKmph: 160,
    hasOhe: true,
    electrificationStatus: '25kV AC',
    loopLinesAvailable: ['LOOP-CNB-02', 'LOOP-TDL-02', 'LOOP-ALJN-02'],
    maxAxleLoadTonnes: 25.0
  },
  {
    id: 'SEC-GZB-YARD-LOOP',
    name: 'Ghaziabad Freight Yard Loop Line',
    code: 'GZB-LOOP-01',
    origin: 'GZB',
    destination: 'GZB',
    direction: 'BOTH',
    lengthKm: 4.8,
    speedLimitKmph: 30,
    hasOhe: true,
    electrificationStatus: '25kV AC',
    loopLinesAvailable: [],
    maxAxleLoadTonnes: 25.0
  }
];

export const STATIONS = [
  { code: 'NDLS', name: 'New Delhi', junction: true, division: 'Delhi (DLI)' },
  { code: 'GZB', name: 'Ghaziabad Jn', junction: true, division: 'Delhi (DLI)' },
  { code: 'ALJN', name: 'Aligarh Jn', junction: true, division: 'Prayagraj (PRYJ)' },
  { code: 'TDL', name: 'Tundla Jn', junction: true, division: 'Prayagraj (PRYJ)' },
  { code: 'ETW', name: 'Etawah Jn', junction: true, division: 'Prayagraj (PRYJ)' },
  { code: 'CNB', name: 'Kanpur Central', junction: true, division: 'Prayagraj (PRYJ)' }
];

export const trackSectionService = {
  getAllSections() {
    return [...TRACK_SECTIONS];
  },

  getSectionById(id) {
    return TRACK_SECTIONS.find(s => s.id === id) || null;
  },

  getAllStations() {
    return [...STATIONS];
  }
};
