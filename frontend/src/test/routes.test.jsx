import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect } from 'vitest';
import AppRoutes from '../routes/AppRoutes';

const OPTS = { timeout: 10000 };

describe('Application Shell & Route Loading Verification', () => {
  it('loads /dashboard route with Operations Overview', async () => {
    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('Operations Overview', {}, OPTS)).toBeInTheDocument();
    expect(await screen.findByText(/Active Monitored Trains/i, {}, OPTS)).toBeInTheDocument();
  });

  it('loads /controller route with Section Controller Workspace', async () => {
    render(
      <MemoryRouter initialEntries={['/controller']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('Section Controller Workspace', {}, OPTS)).toBeInTheDocument();
    const blocks = await screen.findAllByText(/BLOCK SCHEDULING/i, {}, OPTS);
    expect(blocks.length).toBeGreaterThan(0);
  });

  it('loads /operations route with Track Management', async () => {
    render(
      <MemoryRouter initialEntries={['/operations']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('Operations & Track Management', {}, OPTS)).toBeInTheDocument();
    expect(await screen.findByText(/Corridor Track Section Status Matrix/i, {}, OPTS)).toBeInTheDocument();
  });

  it('loads /passengers route with Passenger Information', async () => {
    render(
      <MemoryRouter initialEntries={['/passengers']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('Passenger Information Dashboard', {}, OPTS)).toBeInTheDocument();
    const trains = await screen.findAllByText(/Shatabdi/i, {}, OPTS);
    expect(trains.length).toBeGreaterThan(0);
  });

  it('loads /optimization route with Solver Summary', async () => {
    render(
      <MemoryRouter initialEntries={['/optimization']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('AI Optimization & Analytics Solver', {}, OPTS)).toBeInTheDocument();
    expect(await screen.findByText(/Candidate Time-Slot Comparison Matrix/i, {}, OPTS)).toBeInTheDocument();
  });

  it('loads /predictive-intelligence route with Predictive Railway Intelligence header', async () => {
    render(
      <MemoryRouter initialEntries={['/predictive-intelligence']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('Predictive Railway Intelligence & Operational Forecasting', {}, OPTS)).toBeInTheDocument();
    expect(await screen.findByText(/Predictive ML Session & Governance RBAC/i, {}, OPTS)).toBeInTheDocument();
  });

  it('loads /maintenance route with Maintenance & Defects', async () => {
    render(
      <MemoryRouter initialEntries={['/maintenance']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('Maintenance & Defect Management', {}, OPTS)).toBeInTheDocument();
    expect(await screen.findByText(/Track Defect Inventory & Inspection Log/i, {}, OPTS)).toBeInTheDocument();
  });

  it('loads /network route with Railway Network Topology', async () => {
    render(
      <MemoryRouter initialEntries={['/network']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('Railway Network Topology & Schematics', {}, OPTS)).toBeInTheDocument();
    expect(await screen.findByText(/Station Node Details/i, {}, OPTS)).toBeInTheDocument();
  });

  it('loads /datasets route with Railway Data Ingestion & Quality Hub', async () => {
    render(
      <MemoryRouter initialEntries={['/datasets']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('Railway Data Ingestion & Quality Hub', {}, OPTS)).toBeInTheDocument();
    expect(await screen.findByText(/Authorization & Role Session/i, {}, OPTS)).toBeInTheDocument();
  });

  it('loads /analytics route with Predictive Analytics & Disruption Heatmaps', async () => {
    render(
      <MemoryRouter initialEntries={['/analytics']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('Predictive Analytics & Disruption Heatmaps', {}, OPTS)).toBeInTheDocument();
    expect(await screen.findByText(/Weekly Maintenance Opportunity Windows/i, {}, OPTS)).toBeInTheDocument();
  });

  it('loads /settings route with System Settings', async () => {
    render(
      <MemoryRouter initialEntries={['/settings']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(await screen.findByText('System Settings & Infrastructure', {}, OPTS)).toBeInTheDocument();
    const prefs = await screen.findAllByText(/Application Preferences/i, {}, OPTS);
    expect(prefs.length).toBeGreaterThan(0);
  });
});
