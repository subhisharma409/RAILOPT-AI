import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect } from 'vitest';
import PredictiveIntelligence from '../pages/PredictiveIntelligence';
import { ScenarioProvider } from '../context/ScenarioContext';

describe('PredictiveIntelligence Page', () => {
  it('renders safety disclaimer, synthetic honesty notice, and RBAC session prompt cleanly', async () => {
    render(
      <MemoryRouter>
        <ScenarioProvider>
          <PredictiveIntelligence />
        </ScenarioProvider>
      </MemoryRouter>
    );

    expect(
      await screen.findByText(/Predictive Railway Intelligence & Operational Forecasting/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/SYNTHETIC-DATA-BASED EXPERIMENTS/i)
    ).toBeInTheDocument();
    expect(
      screen.getByLabelText(/ML Username/i)
    ).toBeInTheDocument();
  });
});
