import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import Badge from '../components/common/Badge';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import StatusDot from '../components/common/StatusDot';
import FutureNotice from '../components/common/FutureNotice';
import PageHeader from '../components/common/PageHeader';

describe('Shared Design System Components', () => {
  it('renders Badge with correct variant styling and text', () => {
    render(<Badge variant="emerald">OPERATIONAL</Badge>);
    const badge = screen.getByText('OPERATIONAL');
    expect(badge).toBeInTheDocument();
    expect(badge.className).toContain('text-emerald-300');
  });

  it('renders Button and responds to click events', () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>Acknowledge Alert</Button>);
    const btn = screen.getByRole('button', { name: /Acknowledge Alert/i });
    expect(btn).toBeInTheDocument();
    fireEvent.click(btn);
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('respects disabled state on Button', () => {
    const handleClick = vi.fn();
    render(
      <Button disabled onClick={handleClick}>
        Approve Block
      </Button>
    );
    const btn = screen.getByRole('button', { name: /Approve Block/i });
    expect(btn).toBeDisabled();
    fireEvent.click(btn);
    expect(handleClick).not.toHaveBeenCalled();
  });

  it('renders Card with title, subtitle, and content', () => {
    render(
      <Card title="Track Health" subtitle="Northern Section">
        <div>Sub-content details</div>
      </Card>
    );
    expect(screen.getByText('Track Health')).toBeInTheDocument();
    expect(screen.getByText('Northern Section')).toBeInTheDocument();
    expect(screen.getByText('Sub-content details')).toBeInTheDocument();
  });

  it('renders StatusDot with appropriate color indicator', () => {
    const { container } = render(<StatusDot status="rose" pulse />);
    const dot = container.querySelector('.bg-rose-400');
    expect(dot).toBeInTheDocument();
  });

  it('renders FutureNotice showing strict safety & planned boundary', () => {
    render(
      <FutureNotice
        phase="Phase 3"
        feature="Genetic Optimization Algorithm"
        description="Non-operational in Phase 1."
      />
    );
    expect(screen.getByText(/\[PLANNED CAPABILITY: Phase 3\]/i)).toBeInTheDocument();
    expect(screen.getByText(/Genetic Optimization Algorithm/i)).toBeInTheDocument();
  });

  it('renders PageHeader with title and badge', () => {
    render(
      <PageHeader
        title="Operations Workspace"
        description="Real-time control view"
        badgeText="CONTROL"
      />
    );
    expect(screen.getByText('Operations Workspace')).toBeInTheDocument();
    expect(screen.getByText('Real-time control view')).toBeInTheDocument();
    expect(screen.getByText('CONTROL')).toBeInTheDocument();
  });
});
