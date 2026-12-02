import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter, MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi } from 'vitest';
import Sidebar, { NAV_ITEMS } from '../components/navigation/Sidebar';
import TopNavbar from '../components/navigation/TopNavbar';
import Breadcrumb from '../components/navigation/Breadcrumb';

describe('Navigation Components', () => {
  it('renders all 9 primary navigation items in Sidebar', () => {
    render(
      <BrowserRouter>
        <Sidebar
          isCollapsed={false}
          setIsCollapsed={() => {}}
          mobileOpen={false}
          setMobileOpen={() => {}}
        />
      </BrowserRouter>
    );

    NAV_ITEMS.forEach((item) => {
      expect(screen.getByText(item.label)).toBeInTheDocument();
    });
    expect(screen.getByText(/RAILOPT/i)).toBeInTheDocument();
  });

  it('triggers sidebar collapse toggle callback on button click', () => {
    const handleToggle = vi.fn();
    render(
      <BrowserRouter>
        <Sidebar
          isCollapsed={false}
          setIsCollapsed={handleToggle}
          mobileOpen={false}
          setMobileOpen={() => {}}
        />
      </BrowserRouter>
    );

    const collapseBtn = screen.getByRole('button', { name: /collapse sidebar/i });
    fireEvent.click(collapseBtn);
    expect(handleToggle).toHaveBeenCalledWith(true);
  });

  it('renders TopNavbar with search input and environment indicator', () => {
    render(
      <BrowserRouter>
        <TopNavbar setMobileOpen={() => {}} />
      </BrowserRouter>
    );

    expect(screen.getByPlaceholderText(/search trains/i)).toBeInTheDocument();
    expect(screen.getByText(/LOCAL PROTOTYPE/i)).toBeInTheDocument();
  });

  it('renders Breadcrumb reflecting the current path location', () => {
    render(
      <MemoryRouter initialEntries={['/controller']}>
        <Breadcrumb />
      </MemoryRouter>
    );

    expect(screen.getByText('Section Controller')).toBeInTheDocument();
  });
});
