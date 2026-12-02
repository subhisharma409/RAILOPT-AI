import React from 'react';
import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen, act } from '@testing-library/react';
import { ScenarioProvider, useScenario } from '../context/ScenarioContext';
import { scenarioService, DEFAULT_SCENARIOS } from '../services/scenarioService';

function ScenarioTestConsumer() {
  const {
    scenarios,
    activeScenario,
    switchScenario,
    createScenario,
    duplicateScenario,
    deleteScenario,
    addTrain,
    deleteTrain
  } = useScenario();

  return (
    <div>
      <span data-testid="scenario-count">{scenarios.length}</span>
      <span data-testid="active-scenario-name">{activeScenario?.name}</span>
      <span data-testid="active-train-count">{activeScenario?.trains?.length || 0}</span>
      <button onClick={() => switchScenario('SCEN-02')}>Switch to SCEN-02</button>
      <button onClick={() => duplicateScenario(activeScenario.id)}>Duplicate Active</button>
      <button
        onClick={() =>
          createScenario({
            name: 'New Brand Scenario',
            corridor: 'NDLS-CNB',
            trains: [{ train_number: '99999', train_name: 'Test Train', category: 'Express', priority: 'High', departure_time: '05:00', arrival_time: '09:00', direction: 'UP' }]
          })
        }
      >
        Create Scenario
      </button>
      <button
        onClick={() =>
          addTrain({
            train_number: '88888',
            train_name: 'Added Train',
            category: 'Express',
            priority: 'Medium',
            departure_time: '12:00',
            arrival_time: '16:00',
            direction: 'UP'
          })
        }
      >
        Add Train
      </button>
      <button onClick={() => deleteTrain('88888')}>Delete Train 88888</button>
    </div>
  );
}

describe('Scenario Management & Context Integration', () => {
  beforeEach(() => {
    localStorage.clear();
    scenarioService.resetToDefaults();
  });

  it('initializes with default baseline scenarios', () => {
    render(
      <ScenarioProvider>
        <ScenarioTestConsumer />
      </ScenarioProvider>
    );

    expect(screen.getByTestId('scenario-count').textContent).toBe(String(DEFAULT_SCENARIOS.length));
    expect(screen.getByTestId('active-scenario-name').textContent).toBe(DEFAULT_SCENARIOS[0].name);
  });

  it('switches active scenario correctly', () => {
    render(
      <ScenarioProvider>
        <ScenarioTestConsumer />
      </ScenarioProvider>
    );

    act(() => {
      screen.getByText('Switch to SCEN-02').click();
    });

    expect(screen.getByTestId('active-scenario-name').textContent).toBe(DEFAULT_SCENARIOS[1].name);
  });

  it('duplicates scenario and activates the copy', () => {
    render(
      <ScenarioProvider>
        <ScenarioTestConsumer />
      </ScenarioProvider>
    );

    const initialCount = parseInt(screen.getByTestId('scenario-count').textContent, 10);

    act(() => {
      screen.getByText('Duplicate Active').click();
    });

    expect(parseInt(screen.getByTestId('scenario-count').textContent, 10)).toBe(initialCount + 1);
    expect(screen.getByTestId('active-scenario-name').textContent).toContain('(Copy)');
  });

  it('creates a custom scenario with initial train and selects it', () => {
    render(
      <ScenarioProvider>
        <ScenarioTestConsumer />
      </ScenarioProvider>
    );

    act(() => {
      screen.getByText('Create Scenario').click();
    });

    expect(screen.getByTestId('active-scenario-name').textContent).toBe('New Brand Scenario');
    expect(screen.getByTestId('active-train-count').textContent).toBe('1');
  });

  it('adds and removes trains from the active scenario dynamically', () => {
    render(
      <ScenarioProvider>
        <ScenarioTestConsumer />
      </ScenarioProvider>
    );

    const initialTrains = parseInt(screen.getByTestId('active-train-count').textContent, 10);

    act(() => {
      screen.getByText('Add Train').click();
    });
    expect(parseInt(screen.getByTestId('active-train-count').textContent, 10)).toBe(initialTrains + 1);

    act(() => {
      screen.getByText('Delete Train 88888').click();
    });
    expect(parseInt(screen.getByTestId('active-train-count').textContent, 10)).toBe(initialTrains);
  });
});
