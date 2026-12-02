/**
 * API Client for RailOpt AI Backend Communication
 * Provides typed, resilient HTTP access to all Phase 3 endpoints:
 * - Scenarios
 * - Trains
 * - Track Sections & Stations
 * - Maintenance Blocks
 * - Scheduling Evaluations & Candidate Generation
 * - Auth & RBAC
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

// Token Management
export const TOKEN_KEY = 'railopt_access_token';

export function getAuthToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || null;
  } catch {
    return null;
  }
}

export function setAuthToken(token) {
  try {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  } catch {}
}

async function request(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  const token = getAuthToken();
  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let errorDetail = `HTTP ${response.status} ${response.statusText}`;
    try {
      const errJson = await response.json();
      if (errJson && errJson.detail) {
        errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
      }
    } catch {}
    const error = new Error(errorDetail);
    error.status = response.status;
    throw error;
  }

  if (response.status === 204) {
    return null;
  }

  return await response.json();
}

// Health & System APIs
export async function fetchHealth() {
  try {
    return await request('/health');
  } catch (err) {
    return { status: 'offline', error: err.message };
  }
}

export async function fetchReadiness() {
  try {
    const data = await request('/health/ready');
    return { ...data, isOk: true };
  } catch (err) {
    return {
      status: 'offline',
      ready: false,
      database: { connected: false, error: err.message },
      isOk: false,
    };
  }
}

export async function fetchSystemInfo() {
  try {
    return await request('/system/info');
  } catch (err) {
    return {
      project_name: 'RailOpt AI',
      version: '0.3.0',
      environment: 'local-prototype',
      safety_disclaimer: 'RailOpt AI is a planning and decision-support prototype. Non-operational.',
      offline: true,
    };
  }
}

// Auth APIs
export const authApi = {
  async login(username, password) {
    const data = await request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    if (data.access_token) {
      setAuthToken(data.access_token);
    }
    return data;
  },
  async getProfile() {
    return await request('/auth/me');
  },
  logout() {
    setAuthToken(null);
  },
};

// Scenario APIs
export const scenarioApi = {
  async list() {
    return await request('/scenarios');
  },
  async get(id) {
    return await request(`/scenarios/${id}`);
  },
  async create(data) {
    return await request('/scenarios', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },
  async update(id, data) {
    return await request(`/scenarios/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  },
  async delete(id) {
    return await request(`/scenarios/${id}`, {
      method: 'DELETE',
    });
  },
  async duplicate(id) {
    return await request(`/scenarios/${id}/duplicate`, {
      method: 'POST',
    });
  },
  async resetToDefaults() {
    return await request('/scenarios/reset/defaults', {
      method: 'POST',
    });
  },
};

// Train APIs
export const trainApi = {
  async list(params = {}) {
    const query = new URLSearchParams();
    if (params.scenario_id) query.append('scenario_id', params.scenario_id);
    if (params.search) query.append('search', params.search);
    if (params.category) query.append('category', params.category);
    if (params.direction) query.append('direction', params.direction);
    const qs = query.toString() ? `?${query.toString()}` : '';
    return await request(`/trains${qs}`);
  },
  async get(id) {
    return await request(`/trains/${id}`);
  },
  async create(data) {
    return await request('/trains', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },
  async update(id, data) {
    return await request(`/trains/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  },
  async delete(id) {
    return await request(`/trains/${id}`, {
      method: 'DELETE',
    });
  },
  async bulkImport(scenarioId, trains, replaceExisting = false) {
    return await request('/trains/bulk-import', {
      method: 'POST',
      body: JSON.stringify({
        scenario_id: scenarioId,
        replace_existing: replaceExisting,
        trains,
      }),
    });
  },
};

// Track Section & Topology APIs
export const trackSectionApi = {
  async list() {
    return await request('/track-sections');
  },
  async listStations() {
    return await request('/track-sections/stations/all');
  },
  async get(id) {
    return await request(`/track-sections/${id}`);
  },
};

// Maintenance Block APIs
export const maintenanceApi = {
  async list(params = {}) {
    const query = new URLSearchParams();
    if (params.track_section_id) query.append('track_section_id', params.track_section_id);
    if (params.status) query.append('status', params.status);
    const qs = query.toString() ? `?${query.toString()}` : '';
    return await request(`/maintenance-blocks${qs}`);
  },
  async get(id) {
    return await request(`/maintenance-blocks/${id}`);
  },
  async create(data) {
    return await request('/maintenance-blocks', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },
  async update(id, data) {
    return await request(`/maintenance-blocks/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  },
  async delete(id) {
    return await request(`/maintenance-blocks/${id}`, {
      method: 'DELETE',
    });
  },
  async resetToDefaults() {
    return await request('/maintenance-blocks/reset/defaults', {
      method: 'POST',
    });
  },
};

// Scheduling Evaluation & Candidates APIs
export const schedulingApi = {
  async evaluate(scenarioId, blockDraft) {
    return await request('/scheduling/evaluate', {
      method: 'POST',
      body: JSON.stringify({
        scenario_id: scenarioId,
        block_draft: blockDraft,
      }),
    });
  },
  async getCandidates(scenarioId, blockDraft) {
    return await request('/scheduling/candidates', {
      method: 'POST',
      body: JSON.stringify({
        scenario_id: scenarioId,
        block_draft: blockDraft,
      }),
    });
  },
};
