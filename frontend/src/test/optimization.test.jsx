import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ScenarioProvider } from '../context/ScenarioContext';
import Optimization from '../pages/Optimization/index';
import * as api from '../services/api';

describe('Phase 5 Frontend Optimization Workbench', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('displays explicit offline notice when Optimization backend is unreachable', async () => {
    vi.spyOn(api, 'fetchReadiness').mockResolvedValue({
      status: 'offline',
      ready: false,
      database: { connected: false },
    });

    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Optimization />
        </ScenarioProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Optimization Backend Offline/i)).toBeInTheDocument();
  });

  it('authenticates controller, submits OR-Tools optimization request, renders comparison matrix, breakdown, explanations, and saves review', async () => {
    vi.spyOn(api, 'fetchReadiness').mockResolvedValue({ status: 'ready', ready: true, isOk: true });
    vi.spyOn(api, 'getAuthToken').mockImplementation(() => localStorage.getItem(api.TOKEN_KEY));
    vi.spyOn(api.authApi, 'login').mockImplementation(async () => {
      localStorage.setItem(api.TOKEN_KEY, 'mock-ctrl-jwt');
      return { token_type: 'bearer', expires_in_minutes: 60 };
    });
    vi.spyOn(api.authApi, 'getProfile').mockResolvedValue({
      id: 1,
      username: 'controller_01',
      role: 'CONTROLLER',
      full_name: 'Northern Corridor Controller',
      is_active: true,
    });
    vi.spyOn(api.optimizationApi, 'getConfig').mockResolvedValue({
      config_code: 'DEFAULT',
      name: 'Default Profile',
      w1_train_delay: 3.0,
      w2_affected_trains: 2.0,
      w3_maintenance_conflict: 4.0,
      w4_requested_time_deviation: 1.0,
      w5_priority_penalty: 1.5,
      w6_schedule_change: 0.5,
      time_limit_seconds: 5.0,
      granularity_minutes: 30,
      max_candidates_per_task: 24,
      max_tasks_per_request: 10,
      updated_at: '2026-12-02T16:00:00Z',
    });
    vi.spyOn(api.datasetApi, 'list').mockResolvedValue([]);

    const mockRun = {
      id: 1,
      run_uid: 'OPT-20261202-TEST01',
      scenario_code: 'SCEN-01',
      scenario_name: 'Northern Corridor Peak Timetable',
      solver_name: 'OR-Tools CP-SAT',
      solver_version: '9.15.6755',
      solver_status: 'OPTIMAL',
      execution_time_ms: 14.2,
      num_decision_variables: 18,
      num_constraints: 1,
      objective_value: 0.9167,
      selected_candidate_uid: 'BLK-OPT-01-ALT-01',
      review_status: 'PENDING_REVIEW',
      created_at: '2026-12-02T16:10:00Z',
      request_params_json: {},
      weights_json: { w1_train_delay: 3.0 },
      comparison_json: {
        baseline_feasible: true,
        baseline_objective_score: 2.75,
        baseline_delay_minutes: 90,
        optimized_feasible: true,
        optimized_objective_score: 0.9167,
        optimized_delay_minutes: 0,
        summary: 'Optimized schedule improves objective score by 1.833 (2.750 -> 0.917).',
      },
      hard_constraints_json: [
        {
          constraint_id: 'HC-DUR',
          name: 'Positive Duration & Planning Horizon',
          description: 'All selected candidate windows fit within horizon.',
          satisfied: true,
        },
      ],
      soft_constraints_json: [],
      explanations_json: ['OR-Tools CP-SAT v9.15.6755 completed with status OPTIMAL in 14.2 ms.'],
      warnings_json: [],
      candidates: [
        {
          id: 1,
          candidate_uid: 'BLK-OPT-01-ALT-01',
          task_code: 'BLK-OPT-01',
          task_title: 'GZB Track Tamping',
          track_section_id: 'SEC-NDLS-GZB-UP',
          start_time: '01:00',
          end_time: '04:00',
          duration_minutes: 180,
          deviation_minutes: 300,
          is_baseline: false,
          is_selected: true,
          is_feasible: true,
          rank_order: 1,
          solver_status: 'OPTIMAL',
          objective_score: 0.9167,
          objective_breakdown_json: { weighted: { train_delay_cost: 0.0, requested_time_deviation_cost: 0.4167 } },
          affected_trains_count: 0,
          affected_high_priority_count: 0,
          estimated_delay_minutes: 0,
          max_individual_delay_minutes: 0,
          selection_rationale: 'Selected as best feasible assignment under active objective weights.',
          rejection_reason: null,
        },
        {
          id: 2,
          candidate_uid: 'BLK-OPT-01-REQ',
          task_code: 'BLK-OPT-01',
          task_title: 'GZB Track Tamping',
          track_section_id: 'SEC-NDLS-GZB-UP',
          start_time: '06:00',
          end_time: '09:00',
          duration_minutes: 180,
          deviation_minutes: 0,
          is_baseline: true,
          is_selected: false,
          is_feasible: true,
          rank_order: 2,
          solver_status: 'FEASIBLE',
          objective_score: 2.75,
          objective_breakdown_json: { weighted: { train_delay_cost: 2.25 } },
          affected_trains_count: 2,
          affected_high_priority_count: 2,
          estimated_delay_minutes: 90,
          max_individual_delay_minutes: 45,
          selection_rationale: 'Feasible baseline with 2 High Priority express delays.',
          rejection_reason: null,
        },
      ],
    };

    vi.spyOn(api.optimizationApi, 'listRuns').mockResolvedValue([]);
    const runMock = vi.spyOn(api.optimizationApi, 'runOptimization').mockResolvedValue(mockRun);
    const reviewMock = vi.spyOn(api.optimizationApi, 'reviewRun').mockResolvedValue({
      ...mockRun,
      review_status: 'SELECTED_FOR_REVIEW',
    });

    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Optimization />
        </ScenarioProvider>
      </MemoryRouter>
    );

    const pwdInput = await screen.findByLabelText('Password');
    fireEvent.change(pwdInput, { target: { value: 'demo-input' } });
    fireEvent.click(screen.getByRole('button', { name: /Authenticate Session/i }));

    const runBtn = await screen.findByRole('button', { name: /Run Constraint Optimization/i });
    fireEvent.click(runBtn);

    await waitFor(() => expect(runMock).toHaveBeenCalled());
    expect(await screen.findByText('BLK-OPT-01-ALT-01')).toBeInTheDocument();
    expect(screen.getByText('BLK-OPT-01-REQ')).toBeInTheDocument();
    expect(screen.getByText(/HC-DUR: Positive Duration/i)).toBeInTheDocument();

    const reviewButtons = await screen.findAllByRole('button', { name: /Select for Review/i });
    fireEvent.click(reviewButtons[0]);
    await waitFor(() => expect(reviewMock).toHaveBeenCalled());
    expect(await screen.findByText(/Active operational timetable was NOT altered/i)).toBeInTheDocument();
  });

  it('enforces read-only view for AUDITOR role', async () => {
    localStorage.setItem(api.TOKEN_KEY, 'mock-auditor-jwt');
    vi.spyOn(api, 'fetchReadiness').mockResolvedValue({ status: 'ready', ready: true, isOk: true });
    vi.spyOn(api.authApi, 'getProfile').mockResolvedValue({
      id: 4,
      username: 'auditor_01',
      role: 'AUDITOR',
      full_name: 'Safety Auditor',
      is_active: true,
    });
    vi.spyOn(api.optimizationApi, 'getConfig').mockResolvedValue({
      w1_train_delay: 3.0,
      w2_affected_trains: 2.0,
      w3_maintenance_conflict: 4.0,
      w4_requested_time_deviation: 1.0,
      w5_priority_penalty: 1.5,
      w6_schedule_change: 0.5,
      time_limit_seconds: 5.0,
      granularity_minutes: 30,
    });
    vi.spyOn(api.optimizationApi, 'listRuns').mockResolvedValue([]);
    vi.spyOn(api.datasetApi, 'list').mockResolvedValue([]);

    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Optimization />
        </ScenarioProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Execute Solver: DENIED/i)).toBeInTheDocument();
    expect(screen.getByText(/Review Candidates: DENIED/i)).toBeInTheDocument();
  });
});
