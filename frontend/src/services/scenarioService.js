const STORAGE_KEY = 'RAILOPT_SCENARIOS_V2';
const ACTIVE_SCENARIO_ID_KEY = 'RAILOPT_ACTIVE_SCENARIO_ID_V2';

export const DEFAULT_SCENARIOS = [
  {
    id: 'SCEN-01',
    name: 'Northern Corridor Peak Timetable',
    description: 'Dense mixed-traffic timetable across NDLS-GZB-CNB corridor with premium express and commuter trains.',
    corridor: 'Northern Corridor (NDLS - CNB)',
    isDefault: true,
    createdAt: '2026-11-01T08:00:00Z',
    trains: [
      { id: 't-12001', train_number: '12001', train_name: 'Shatabdi Express', category: 'Express', origin: 'NDLS', destination: 'CNB', priority: 'High', departure_time: '06:00', arrival_time: '10:30', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-12002', train_number: '12002', train_name: 'Bhopal Shatabdi', category: 'Express', origin: 'CNB', destination: 'NDLS', priority: 'High', departure_time: '14:40', arrival_time: '19:15', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-12423', train_number: '12423', train_name: 'Rajdhani Express', category: 'Express', origin: 'NDLS', destination: 'CNB', priority: 'High', departure_time: '16:55', arrival_time: '20:45', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-12424', train_number: '12424', train_name: 'Dibrugarh Rajdhani', category: 'Express', origin: 'CNB', destination: 'NDLS', priority: 'High', departure_time: '08:30', arrival_time: '12:20', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-22436', train_number: '22436', train_name: 'Vande Bharat Express', category: 'Express', origin: 'NDLS', destination: 'CNB', priority: 'High', departure_time: '06:00', arrival_time: '14:00', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-22435', train_number: '22435', train_name: 'Vande Bharat Return', category: 'Express', origin: 'CNB', destination: 'NDLS', priority: 'High', departure_time: '15:00', arrival_time: '23:00', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-12301', train_number: '12301', train_name: 'Howrah Rajdhani', category: 'Express', origin: 'NDLS', destination: 'CNB', priority: 'High', departure_time: '16:50', arrival_time: '21:30', track_section: 'SEC-GZB-CNB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-12302', train_number: '12302', train_name: 'Howrah Rajdhani Return', category: 'Express', origin: 'CNB', destination: 'NDLS', priority: 'High', departure_time: '04:10', arrival_time: '09:55', track_section: 'SEC-NDLS-GZB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-14217', train_number: '14217', train_name: 'Unchahar Express', category: 'Passenger', origin: 'CNB', destination: 'NDLS', priority: 'Medium', departure_time: '05:30', arrival_time: '14:15', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-14218', train_number: '14218', train_name: 'Unchahar Express Up', category: 'Passenger', origin: 'NDLS', destination: 'CNB', priority: 'Medium', departure_time: '21:10', arrival_time: '05:40', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-64581', train_number: '64581', train_name: 'Ghaziabad Shuttle 1', category: 'Passenger', origin: 'NDLS', destination: 'GZB', priority: 'Low', departure_time: '08:15', arrival_time: '09:20', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-64582', train_number: '64582', train_name: 'Ghaziabad Shuttle Return', category: 'Passenger', origin: 'GZB', destination: 'NDLS', priority: 'Low', departure_time: '09:40', arrival_time: '10:45', track_section: 'SEC-NDLS-GZB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-64583', train_number: '64583', train_name: 'Aligarh MEMU Express', category: 'Passenger', origin: 'NDLS', destination: 'GZB', priority: 'Medium', departure_time: '12:00', arrival_time: '13:10', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-64584', train_number: '64584', train_name: 'Aligarh MEMU Return', category: 'Passenger', origin: 'GZB', destination: 'NDLS', priority: 'Medium', departure_time: '13:30', arrival_time: '14:40', track_section: 'SEC-NDLS-GZB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-64585', train_number: '64585', train_name: 'Delhi Evening Commuter', category: 'Passenger', origin: 'NDLS', destination: 'GZB', priority: 'Low', departure_time: '18:00', arrival_time: '19:10', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-64586', train_number: '64586', train_name: 'Delhi Night Commuter', category: 'Passenger', origin: 'GZB', destination: 'NDLS', priority: 'Low', departure_time: '19:40', arrival_time: '20:50', track_section: 'SEC-NDLS-GZB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-FR-801', train_number: 'FR-801', train_name: 'Automobile Carrier', category: 'Freight', origin: 'GZB', destination: 'CNB', priority: 'Low', departure_time: '01:30', arrival_time: '05:30', track_section: 'SEC-GZB-CNB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-FR-802', train_number: 'FR-802', train_name: 'Container Freight', category: 'Freight', origin: 'CNB', destination: 'GZB', priority: 'Low', departure_time: '02:15', arrival_time: '06:45', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-FR-803', train_number: 'FR-803', train_name: 'Thermal Coal Rake A', category: 'Freight', origin: 'NDLS', destination: 'CNB', priority: 'Medium', departure_time: '23:15', arrival_time: '04:30', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-FR-804', train_number: 'FR-804', train_name: 'Grain Special Goods', category: 'Freight', origin: 'CNB', destination: 'NDLS', priority: 'Low', departure_time: '10:00', arrival_time: '15:20', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-FR-805', train_number: 'FR-805', train_name: 'POL Oil Tanker', category: 'Freight', origin: 'GZB', destination: 'CNB', priority: 'Medium', departure_time: '22:00', arrival_time: '03:10', track_section: 'SEC-GZB-CNB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-FR-806', train_number: 'FR-806', train_name: 'Steel Rake Express', category: 'Freight', origin: 'CNB', destination: 'GZB', priority: 'Low', departure_time: '11:45', arrival_time: '17:15', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't-SP-901', train_number: 'SP-901', train_name: 'Track Recording Car', category: 'Special', origin: 'NDLS', destination: 'GZB', priority: 'High', departure_time: '11:15', arrival_time: '12:30', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't-SP-902', train_number: 'SP-902', train_name: 'OHE Tower Wagon', category: 'Special', origin: 'GZB', destination: 'CNB', priority: 'Medium', departure_time: '13:45', arrival_time: '16:00', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' }
    ]
  },
  {
    id: 'SCEN-02',
    name: 'Night Freight Priority Corridor',
    description: 'Heavy nocturnal freight traffic configuration with dedicated windows for heavy haul rakes.',
    corridor: 'Northern Corridor (NDLS - CNB)',
    isDefault: true,
    createdAt: '2026-11-05T10:00:00Z',
    trains: [
      { id: 't2-12001', train_number: '12001', train_name: 'Shatabdi Express', category: 'Express', origin: 'NDLS', destination: 'CNB', priority: 'High', departure_time: '06:00', arrival_time: '10:30', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't2-12002', train_number: '12002', train_name: 'Bhopal Shatabdi', category: 'Express', origin: 'CNB', destination: 'NDLS', priority: 'High', departure_time: '14:40', arrival_time: '19:15', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't2-22436', train_number: '22436', train_name: 'Vande Bharat Express', category: 'Express', origin: 'NDLS', destination: 'CNB', priority: 'High', departure_time: '06:00', arrival_time: '14:00', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't2-FR-910', train_number: 'FR-910', train_name: 'Heavy Haul Coal 1', category: 'Freight', origin: 'NDLS', destination: 'CNB', priority: 'High', departure_time: '00:30', arrival_time: '04:45', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't2-FR-911', train_number: 'FR-911', train_name: 'Heavy Haul Coal 2', category: 'Freight', origin: 'GZB', destination: 'CNB', priority: 'High', departure_time: '01:15', arrival_time: '05:30', track_section: 'SEC-GZB-CNB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't2-FR-912', train_number: 'FR-912', train_name: 'Container Rake Express', category: 'Freight', origin: 'CNB', destination: 'NDLS', priority: 'Medium', departure_time: '02:00', arrival_time: '07:15', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' },
      { id: 't2-FR-913', train_number: 'FR-913', train_name: 'Fertilizer Special', category: 'Freight', origin: 'NDLS', destination: 'GZB', priority: 'Low', departure_time: '03:00', arrival_time: '04:30', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't2-FR-914', train_number: 'FR-914', train_name: 'Automobile Carrier 2', category: 'Freight', origin: 'CNB', destination: 'GZB', priority: 'Medium', departure_time: '23:30', arrival_time: '03:45', track_section: 'SEC-GZB-CNB-DN', direction: 'DN', status: 'SCHEDULED' }
    ]
  },
  {
    id: 'SCEN-03',
    name: 'Weekend Maintenance Corridor',
    description: 'Reduced passenger service schedule designed for major civil engineering and OHE maintenance blocks.',
    corridor: 'Northern Corridor (NDLS - CNB)',
    isDefault: true,
    createdAt: '2026-11-10T12:00:00Z',
    trains: [
      { id: 't3-12001', train_number: '12001', train_name: 'Shatabdi Express', category: 'Express', origin: 'NDLS', destination: 'CNB', priority: 'High', departure_time: '06:00', arrival_time: '10:30', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't3-12423', train_number: '12423', train_name: 'Rajdhani Express', category: 'Express', origin: 'NDLS', destination: 'CNB', priority: 'High', departure_time: '16:55', arrival_time: '20:45', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't3-64581', train_number: '64581', train_name: 'Ghaziabad Shuttle', category: 'Passenger', origin: 'NDLS', destination: 'GZB', priority: 'Low', departure_time: '09:15', arrival_time: '10:25', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't3-FR-801', train_number: 'FR-801', train_name: 'Weekend Goods Special', category: 'Freight', origin: 'GZB', destination: 'CNB', priority: 'Low', departure_time: '01:30', arrival_time: '05:30', track_section: 'SEC-GZB-CNB-UP', direction: 'UP', status: 'SCHEDULED' },
      { id: 't3-SP-901', train_number: 'SP-901', train_name: 'Safety Inspection Rake', category: 'Special', origin: 'NDLS', destination: 'GZB', priority: 'High', departure_time: '10:00', arrival_time: '11:15', track_section: 'SEC-NDLS-GZB-UP', direction: 'UP', status: 'SCHEDULED' }
    ]
  }
];

export const scenarioService = {
  getAllScenarios() {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored);
        if (Array.isArray(parsed) && parsed.length > 0) {
          return parsed;
        }
      }
    } catch (e) {
      console.warn('[scenarioService] Error reading localStorage, returning defaults', e);
    }
    // Initialize with defaults if empty
    this.saveAllScenarios(DEFAULT_SCENARIOS);
    return JSON.parse(JSON.stringify(DEFAULT_SCENARIOS));
  },

  saveAllScenarios(scenarios) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(scenarios));
    } catch (e) {
      console.error('[scenarioService] Error saving to localStorage', e);
    }
  },

  getScenarioById(id) {
    const list = this.getAllScenarios();
    return list.find(s => s.id === id) || null;
  },

  getActiveScenarioId() {
    try {
      const stored = localStorage.getItem(ACTIVE_SCENARIO_ID_KEY);
      if (stored) return stored;
    } catch (e) {
      console.warn('[scenarioService] Error reading active scenario ID', e);
    }
    return DEFAULT_SCENARIOS[0].id;
  },

  setActiveScenarioId(id) {
    try {
      localStorage.setItem(ACTIVE_SCENARIO_ID_KEY, id);
    } catch (e) {
      console.error('[scenarioService] Error setting active scenario ID', e);
    }
  },

  saveScenario(scenario) {
    const scenarios = this.getAllScenarios();
    const idx = scenarios.findIndex(s => s.id === scenario.id);
    if (idx >= 0) {
      scenarios[idx] = { ...scenarios[idx], ...scenario, updatedAt: new Date().toISOString() };
    } else {
      scenarios.push({
        ...scenario,
        id: scenario.id || `SCEN-${Date.now()}`,
        createdAt: new Date().toISOString()
      });
    }
    this.saveAllScenarios(scenarios);
    return scenario;
  },

  duplicateScenario(id) {
    const scenarios = this.getAllScenarios();
    const source = scenarios.find(s => s.id === id);
    if (!source) return null;

    const newId = `SCEN-COPY-${Date.now().toString().slice(-6)}`;
    const duplicate = {
      ...JSON.parse(JSON.stringify(source)),
      id: newId,
      name: `${source.name} (Copy)`,
      isDefault: false,
      isCustom: true,
      createdAt: new Date().toISOString()
    };

    scenarios.push(duplicate);
    this.saveAllScenarios(scenarios);
    return duplicate;
  },

  deleteScenario(id) {
    let scenarios = this.getAllScenarios();
    const toDelete = scenarios.find(s => s.id === id);
    if (!toDelete || toDelete.isDefault) {
      // Prevent deleting default baseline scenario
      return false;
    }
    scenarios = scenarios.filter(s => s.id !== id);
    this.saveAllScenarios(scenarios);
    return true;
  },

  resetToDefaults() {
    this.saveAllScenarios(DEFAULT_SCENARIOS);
    this.setActiveScenarioId(DEFAULT_SCENARIOS[0].id);
    return JSON.parse(JSON.stringify(DEFAULT_SCENARIOS));
  }
};
