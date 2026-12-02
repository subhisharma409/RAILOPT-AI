import React from 'react';

const COLORS = {
  emerald: 'bg-emerald-400',
  amber: 'bg-amber-400',
  rose: 'bg-rose-400',
  sky: 'bg-sky-400',
  slate: 'bg-slate-400',
};

const GLOWS = {
  emerald: 'bg-emerald-500/40',
  amber: 'bg-amber-500/40',
  rose: 'bg-rose-500/40',
  sky: 'bg-sky-500/40',
  slate: 'bg-slate-500/40',
};

export default function StatusDot({ status = 'emerald', pulse = false, size = 'sm' }) {
  const dotColor = COLORS[status] || COLORS.slate;
  const glowColor = GLOWS[status] || GLOWS.slate;
  const sizeClass = size === 'xs' ? 'w-1.5 h-1.5' : size === 'md' ? 'w-2.5 h-2.5' : 'w-2 h-2';

  return (
    <span className="relative flex items-center justify-center">
      {pulse && (
        <span
          className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${glowColor}`}
        />
      )}
      <span className={`relative inline-flex rounded-full ${sizeClass} ${dotColor}`} />
    </span>
  );
}
