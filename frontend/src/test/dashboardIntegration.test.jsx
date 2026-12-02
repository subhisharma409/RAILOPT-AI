import React from 'react';
import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ScenarioProvider } from '../context/ScenarioContext';
import Controller from '../pages/Controller/index';
import Passengers from '../pages/Passengers/index';
import { scenarioService } from '../services/scenarioService';

describe('Dashboard and Workspace Integration', () => {
  beforeEach(() => {
    localStorage.clear();
    scenarioService.resetToDefaults();
  });

  it('renders Section Controller workspace with scenario selector and draft scheduling', async () => {
    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Controller />
        </ScenarioProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('Section Controller Workspace')).toBeDefined();
    expect(screen.getByText('TIMETABLE SCENARIO:')).toBeDefined();
    expect(screen.getByText('BLOCK SCHEDULING & CONFLICT PREVIEW')).toBeDefined();
    expect(screen.getByText('BLOCK DRAFT SPECIFICATION')).toBeDefined();
    expect(screen.getByText('SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION')).toBeDefined();
  });

  it('switches between Scheduling and Timetable tabs on Controller page', async () => {
    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Controller />
        </ScenarioProvider>
      </MemoryRouter>
    );

    const timetableTabBtn = screen.getByText(/TIMETABLE EXPLORER/i);
    act(() => {
      timetableTabBtn.click();
    });

    expect(screen.getByText('TRAIN NO')).toBeDefined();
    expect(screen.getByText('Shatabdi Express')).toBeDefined();
  });

  it('renders Passenger Information Dashboard with train search and operational advisory', () => {
    render(
      <MemoryRouter>
        <ScenarioProvider>
          <Passengers />
        </ScenarioProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('Passenger Information Dashboard')).toBeDefined();
    expect(screen.getByText(/OPERATIONAL ADVISORY/i)).toBeDefined();
    expect(screen.getByPlaceholderText(/Search by train number/i)).toBeDefined();
  });
});
