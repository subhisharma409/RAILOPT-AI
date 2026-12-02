import React, { lazy, Suspense } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import AppShell from '../layouts/AppShell';
import { ScenarioProvider } from '../context/ScenarioContext';

// Code-splitting via dynamic imports for optimized chunk sizes
const Dashboard = lazy(() => import('../pages/Dashboard'));
const Controller = lazy(() => import('../pages/Controller'));
const Operations = lazy(() => import('../pages/Operations'));
const Passengers = lazy(() => import('../pages/Passengers'));
const Optimization = lazy(() => import('../pages/Optimization'));
const PredictiveIntelligence = lazy(() => import('../pages/PredictiveIntelligence'));
const Maintenance = lazy(() => import('../pages/Maintenance'));
const Network = lazy(() => import('../pages/Network'));
const Datasets = lazy(() => import('../pages/Datasets'));
const Analytics = lazy(() => import('../pages/Analytics'));
const Settings = lazy(() => import('../pages/Settings'));

function PageLoader() {
  return (
    <div className="flex items-center justify-center p-12 text-xs font-mono text-slate-400 animate-pulse">
      Loading workspace view...
    </div>
  );
}

export default function AppRoutes() {
  return (
    <ScenarioProvider>
      <Routes>
        <Route element={<AppShell />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route
          path="/dashboard"
          element={
            <Suspense fallback={<PageLoader />}>
              <Dashboard />
            </Suspense>
          }
        />
        <Route
          path="/controller"
          element={
            <Suspense fallback={<PageLoader />}>
              <Controller />
            </Suspense>
          }
        />
        <Route
          path="/operations"
          element={
            <Suspense fallback={<PageLoader />}>
              <Operations />
            </Suspense>
          }
        />
        <Route
          path="/passengers"
          element={
            <Suspense fallback={<PageLoader />}>
              <Passengers />
            </Suspense>
          }
        />
        <Route
          path="/optimization"
          element={
            <Suspense fallback={<PageLoader />}>
              <Optimization />
            </Suspense>
          }
        />
        <Route
          path="/predictive-intelligence"
          element={
            <Suspense fallback={<PageLoader />}>
              <PredictiveIntelligence />
            </Suspense>
          }
        />
        <Route
          path="/maintenance"
          element={
            <Suspense fallback={<PageLoader />}>
              <Maintenance />
            </Suspense>
          }
        />
        <Route
          path="/network"
          element={
            <Suspense fallback={<PageLoader />}>
              <Network />
            </Suspense>
          }
        />
        <Route
          path="/datasets"
          element={
            <Suspense fallback={<PageLoader />}>
              <Datasets />
            </Suspense>
          }
        />
        <Route
          path="/analytics"
          element={
            <Suspense fallback={<PageLoader />}>
              <Analytics />
            </Suspense>
          }
        />
        <Route
          path="/settings"
          element={
            <Suspense fallback={<PageLoader />}>
              <Settings />
            </Suspense>
          }
        />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Route>
    </Routes>
    </ScenarioProvider>
  );
}
