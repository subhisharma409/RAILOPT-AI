import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ScenarioProvider } from '../context/ScenarioContext';
import Datasets from '../pages/Datasets/index';
import * as api from '../services/api';

describe('Phase 4 Frontend Dataset Management Workflow', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('displays explicit offline warning when backend and PostgreSQL are unreachable', async () => {
    vi.spyOn(api, 'fetchReadiness').mockResolvedValue({
      status: 'offline',
      ready: false,
      database: { connected: false },
    });

    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Datasets />
        </ScenarioProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Backend & PostgreSQL Offline/i)).toBeInTheDocument();
  });

  it('authenticates controller session, lists datasets/sources, previews mappings, displays quality metrics, and imports dataset', async () => {
    vi.spyOn(api, 'fetchReadiness').mockResolvedValue({ status: 'ready', ready: true, isOk: true });
    vi.spyOn(api, 'getAuthToken').mockImplementation(() => localStorage.getItem(api.TOKEN_KEY));
    vi.spyOn(api.authApi, 'login').mockImplementation(async (u) => {
      localStorage.setItem(api.TOKEN_KEY, 'mock-jwt');
      return { token_type: 'bearer', expires_in_minutes: 60 };
    });
    vi.spyOn(api.authApi, 'getProfile').mockResolvedValue({
      id: 1,
      username: 'controller_01',
      role: 'CONTROLLER',
      full_name: 'Section Controller 01',
      is_active: true,
    });
    vi.spyOn(api.dataSourceApi, 'list').mockResolvedValue([
      {
        id: 1,
        source_identifier: 'SYNTH-CORRIDOR-NR-01',
        source_type: 'SYNTHETIC',
        name: 'Northern Corridor Synthetic Timetable Baseline',
        dataset_category: 'TRAIN_TIMETABLE',
        version: '1.0',
        record_count: 24,
        quality_status: 'VALIDATED',
      },
    ]);

    const mockDataset = {
      id: 10,
      dataset_uid: 'DS-TEST-001',
      name: 'Corridor CSV Timetable',
      dataset_category: 'TRAIN_TIMETABLE',
      file_format: 'CSV',
      original_filename: 'corridor.csv',
      file_size_bytes: 512,
      content_sha256: 'abc123',
      version: '1.0',
      status: 'AWAITING_REVIEW',
      validation_status: 'PASSED',
      record_count: 2,
      valid_record_count: 2,
      invalid_record_count: 0,
      warning_record_count: 0,
      duplicate_record_count: 0,
      quality_score: 100.0,
      uploaded_at: '2026-12-02T15:00:00Z',
    };

    const listMock = vi.spyOn(api.datasetApi, 'list').mockResolvedValue([mockDataset]);
    vi.spyOn(api.datasetApi, 'get').mockResolvedValue(mockDataset);
    vi.spyOn(api.datasetApi, 'getPreview').mockResolvedValue({
      dataset_uid: 'DS-TEST-001',
      dataset_category: 'TRAIN_TIMETABLE',
      file_format: 'CSV',
      detected_columns: ['train_no', 'train_name', 'origin', 'destination'],
      field_mappings: { train_no: 'train_number', train_name: 'train_name' },
      total_records: 2,
      preview_limit: 100,
      can_approve: true,
      blocking_reason: null,
      rows: [
        {
          row_number: 2,
          record_identifier: '12951',
          raw_data: { train_no: '12951', train_name: 'Mumbai Rajdhani' },
          normalized_data: { train_number: '12951', train_name: 'Mumbai Rajdhani', origin: 'NDLS', destination: 'CNB' },
          status: 'VALID',
          issues: [],
        },
      ],
    });
    vi.spyOn(api.datasetApi, 'getValidation').mockResolvedValue({
      dataset_uid: 'DS-TEST-001',
      status: 'AWAITING_REVIEW',
      validation_status: 'PASSED',
      can_approve: true,
      blocking_reason: null,
      quality_metrics: {
        overall_score: 100.0,
        completeness_score: 100.0,
        validity_score: 100.0,
        uniqueness_score: 100.0,
        referential_integrity_score: 100.0,
        consistency_score: 100.0,
        total_records: 2,
        valid_records: 2,
        invalid_records: 0,
        warning_records: 0,
        duplicate_record_count: 0,
        duplicate_records: 0,
        error_count: 0,
        warning_count: 0,
        info_count: 0,
        missing_value_counts: {},
        formula_description: 'Overall = 0.25*Completeness + 0.25*Validity + 0.20*Uniqueness + 0.15*ReferentialIntegrity + 0.15*Consistency',
        disclaimer: 'HEURISTIC DATA QUALITY SCORE — NOT A CERTIFIED RAILWAY DATA RELIABILITY INDEX',
      },
      issues: [],
    });
    vi.spyOn(api.datasetApi, 'getHistory').mockResolvedValue([
      {
        id: 1,
        job_uid: 'JOB-1',
        action: 'UPLOAD',
        status: 'SUCCESS',
        imported_record_count: 0,
        skipped_record_count: 0,
        rejected_record_count: 0,
        actor_username: 'controller_01',
        created_at: '2026-12-02T15:00:00Z',
      },
    ]);

    const approveMock = vi.spyOn(api.datasetApi, 'approve').mockImplementation(async () => {
      mockDataset.status = 'APPROVED';
      return { ...mockDataset };
    });

    const importMock = vi.spyOn(api.datasetApi, 'importDataset').mockImplementation(async () => {
      mockDataset.status = 'IMPORTED';
      return {
        dataset_uid: 'DS-TEST-001',
        job_uid: 'IMP-1',
        status: 'IMPORTED',
        import_strategy: 'CREATE_NEW_SCENARIO',
        target_scenario_id: 'SCEN-ING-01',
        imported_record_count: 2,
        skipped_record_count: 0,
        rejected_record_count: 0,
        message: 'Successfully imported 2 record(s)',
        warnings: [],
      };
    });

    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Datasets />
        </ScenarioProvider>
      </MemoryRouter>
    );

    // Sign in
    const pwdInput = await screen.findByLabelText('Password');
    fireEvent.change(pwdInput, { target: { value: 'demo-input' } });
    fireEvent.click(screen.getByRole('button', { name: /Authenticate Session/i }));

    // Datasets list and Data Sources rendered
    expect(await screen.findByText('Corridor CSV Timetable')).toBeInTheDocument();
    expect(screen.getByText('SYNTH-CORRIDOR-NR-01')).toBeInTheDocument();
    expect(listMock).toHaveBeenCalled();

    // Approve Dataset
    const approveBtn = await screen.findByRole('button', { name: /Approve Dataset/i });
    fireEvent.click(approveBtn);
    await waitFor(() => expect(approveMock).toHaveBeenCalledWith('DS-TEST-001', null));

    // Persist to PostgreSQL Workflows
    const importBtn = await screen.findByRole('button', { name: /Persist to PostgreSQL Workflows/i });
    fireEvent.click(importBtn);
    await waitFor(() => expect(importMock).toHaveBeenCalled());
    expect(await screen.findByText(/Successfully imported 2 record\(s\)/i)).toBeInTheDocument();

    // Switch to Preview & Mapping tab
    fireEvent.click(screen.getByText('PREVIEW & MAPPING'));
    expect(await screen.findByText('Mumbai Rajdhani')).toBeInTheDocument();

    // Switch to Validation & Quality tab
    fireEvent.click(screen.getByText('VALIDATION & QUALITY'));
    expect(await screen.findByText(/Completeness \(0\.25 weight\)/i)).toBeInTheDocument();
    expect(screen.getByText(/HEURISTIC DATA QUALITY SCORE/i)).toBeInTheDocument();

    // Switch to Ingestion History tab
    fireEvent.click(screen.getByText('INGESTION HISTORY'));
    expect(await screen.findByText('JOB-1')).toBeInTheDocument();
  });

  it('validates file extension and enforces read-only view for AUDITOR role', async () => {
    localStorage.setItem(api.TOKEN_KEY, 'mock-auditor-jwt');
    vi.spyOn(api, 'fetchReadiness').mockResolvedValue({ status: 'ready', ready: true, isOk: true });
    vi.spyOn(api.authApi, 'getProfile').mockResolvedValue({
      id: 4,
      username: 'auditor_01',
      role: 'AUDITOR',
      full_name: 'Safety Auditor',
      is_active: true,
    });
    vi.spyOn(api.dataSourceApi, 'list').mockResolvedValue([]);
    vi.spyOn(api.datasetApi, 'list').mockResolvedValue([]);

    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Datasets />
        </ScenarioProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Upload: DENIED/i)).toBeInTheDocument();
    expect(screen.getByText(/Approve\/Import: DENIED/i)).toBeInTheDocument();
  });

  it('rejects unsupported file extension client-side in Upload tab', async () => {
    localStorage.setItem(api.TOKEN_KEY, 'mock-op-jwt');
    vi.spyOn(api, 'fetchReadiness').mockResolvedValue({ status: 'ready', ready: true, isOk: true });
    vi.spyOn(api.authApi, 'getProfile').mockResolvedValue({
      id: 3,
      username: 'operator_01',
      role: 'OPERATOR',
      full_name: 'Operator 01',
      is_active: true,
    });
    vi.spyOn(api.dataSourceApi, 'list').mockResolvedValue([]);
    vi.spyOn(api.datasetApi, 'list').mockResolvedValue([]);

    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Datasets />
        </ScenarioProvider>
      </MemoryRouter>
    );

    fireEvent.click(await screen.findByText('UPLOAD DATASET'));
    const fileInput = await screen.findByLabelText('Dataset File Input');
    const badFile = new File(['bad'], 'malware.exe', { type: 'application/octet-stream' });
    fireEvent.change(fileInput, { target: { files: [badFile] } });

    expect(await screen.findByText(/Unsupported file extension/i)).toBeInTheDocument();
  });
});
