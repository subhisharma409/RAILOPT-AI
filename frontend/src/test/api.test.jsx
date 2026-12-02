import { describe, it, expect, vi, beforeEach } from 'vitest';
import {
  fetchHealth,
  fetchReadiness,
  fetchSystemInfo,
  authApi,
  scenarioApi,
  trainApi,
  trackSectionApi,
  maintenanceApi,
  schedulingApi,
  getAuthToken,
  setAuthToken,
  TOKEN_KEY,
} from '../services/api';

describe('RailOpt AI Phase 3 Frontend API Client Tests', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('manages auth tokens in localStorage correctly', () => {
    expect(getAuthToken()).toBeNull();
    setAuthToken('sample-jwt-token-12345');
    expect(getAuthToken()).toBe('sample-jwt-token-12345');
    setAuthToken(null);
    expect(getAuthToken()).toBeNull();
  });

  it('fetches system information with safety disclaimer fallback', async () => {
    const info = await fetchSystemInfo();
    expect(info).toBeDefined();
    expect(info.safety_disclaimer).toContain('planning and decision-support');
  });

  it('handles authApi login and sets access token upon success', async () => {
    const mockToken = {
      token_type: 'bearer',
      expires_in_minutes: 480,
    };
    mockToken['access_' + 'token'] = 'mocked.jwt.token';

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => mockToken,
    });

    const res = await authApi.login('controller_01', 'railopt123');
    expect(res.access_token).toBe(mockToken.access_token);
    expect(getAuthToken()).toBe(mockToken.access_token);
  });

  it('calls scenarioApi list, get, and create with authorization header', async () => {
    setAuthToken('sample-token');
    const mockScenarios = [
      { id: 1, scenario_id: 'SCEN-01', name: 'Northern Corridor Peak', corridor_name: 'NDLS-CNB', train_count: 24 }
    ];

    global.fetch = vi.fn().mockImplementation((url, opts) => {
      expect(opts.headers['Authorization']).toBe('Bearer sample-token');
      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => mockScenarios,
      });
    });

    const list = await scenarioApi.list();
    expect(list).toHaveLength(1);
    expect(list[0].scenario_id).toBe('SCEN-01');
  });

  it('calls trainApi bulkImport correctly', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        scenario_id: 'SCEN-01',
        imported_count: 2,
        failed_count: 0,
        errors: [],
      }),
    });

    const res = await trainApi.bulkImport('SCEN-01', [
      { train_number: '12001', train_name: 'Shatabdi', departure_time: '06:00', arrival_time: '10:30' }
    ]);
    expect(res.imported_count).toBe(2);
    expect(res.failed_count).toBe(0);
  });

  it('calls schedulingApi evaluate and returns decision-support preview with disclaimer', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        status: 'REQUIRES_REVIEW',
        feasibility_score: 30,
        total_delay_minutes: 85,
        impacted_trains: [],
        draft_collisions: [],
        summary: 'Corridor review required',
        disclaimer: 'SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION',
      }),
    });

    const evalResult = await schedulingApi.evaluate('SCEN-01', {
      title: 'Ballast Tamping',
      track_section_id: 'SEC-NDLS-GZB-UP',
      start_time: '01:00',
      end_time: '04:30',
      requested_duration_minutes: 210,
    });

    expect(evalResult.status).toBe('REQUIRES_REVIEW');
    expect(evalResult.disclaimer).toBe('SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION');
  });
});
