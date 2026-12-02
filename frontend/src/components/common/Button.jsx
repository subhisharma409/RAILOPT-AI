import React from 'react';

const VARIANTS = {
  primary:
    'bg-amber-500 hover:bg-amber-600 active:bg-amber-700 text-slate-950 font-semibold shadow-sm shadow-amber-500/20',
  secondary:
    'bg-railway-surface hover:bg-slate-800 text-slate-200 border border-railway-border font-medium',
  outline:
    'bg-transparent hover:bg-railway-surface/60 text-slate-300 border border-railway-border hover:border-slate-500',
  ghost:
    'bg-transparent hover:bg-railway-surface/60 text-slate-300 hover:text-white',
  danger:
    'bg-rose-600/80 hover:bg-rose-600 text-white font-medium border border-rose-500/50',
};

export default function Button({
  children,
  variant = 'secondary',
  size = 'md',
  onClick,
  disabled = false,
  className = '',
  icon: Icon,
  type = 'button',
  ...props
}) {
  const sizeClasses =
    size === 'sm'
      ? 'text-xs px-2.5 py-1.5 gap-1.5'
      : size === 'lg'
      ? 'text-base px-5 py-2.5 gap-2.5'
      : 'text-sm px-3.5 py-2 gap-2';

  const variantClass = VARIANTS[variant] || VARIANTS.secondary;

  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`inline-flex items-center justify-center rounded transition-colors duration-150 focus:outline-none focus:ring-1 focus:ring-amber-400 disabled:opacity-40 disabled:cursor-not-allowed ${sizeClasses} ${variantClass} ${className}`}
      {...props}
    >
      {Icon && <Icon className="w-4 h-4 shrink-0" />}
      {children}
    </button>
  );
}
