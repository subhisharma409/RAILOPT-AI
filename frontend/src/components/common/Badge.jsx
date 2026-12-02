import React from 'react';

const VARIANTS = {
  amber: 'bg-amber-950/60 text-amber-300 border-amber-800/80',
  emerald: 'bg-emerald-950/60 text-emerald-300 border-emerald-800/80',
  rose: 'bg-rose-950/60 text-rose-300 border-rose-800/80',
  sky: 'bg-sky-950/60 text-sky-300 border-sky-800/80',
  slate: 'bg-slate-800/60 text-slate-300 border-slate-700',
  orange: 'bg-orange-950/60 text-orange-300 border-orange-800/80',
};

export default function Badge({ children, variant = 'slate', size = 'sm', className = '' }) {
  const sizeClasses = size === 'xs' ? 'text-[10px] px-1.5 py-0.5' : 'text-xs px-2 py-0.5';
  const variantClass = VARIANTS[variant] || VARIANTS.slate;

  return (
    <span
      className={`inline-flex items-center gap-1 font-mono font-medium rounded border uppercase tracking-wider ${sizeClasses} ${variantClass} ${className}`}
    >
      {children}
    </span>
  );
}
