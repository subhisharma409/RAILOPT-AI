import React from 'react';
import { Info, Lock } from 'lucide-react';

export default function FutureNotice({
  phase = 'Phase 2',
  feature = 'Optimization Engine & Live Solver',
  description = 'Live execution controls and automated actions are deactivated in Phase 1 (Foundation & Architecture).',
}) {
  return (
    <div className="flex items-start gap-3 p-3.5 rounded border border-amber-900/60 bg-amber-950/20 text-amber-200/90 text-xs font-mono">
      <div className="p-1 rounded bg-amber-900/40 text-amber-400 shrink-0">
        <Lock className="w-4 h-4" />
      </div>
      <div className="space-y-0.5 min-w-0">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
          <span className="font-semibold text-amber-300 uppercase tracking-wider">
            [PLANNED CAPABILITY: {phase}]
          </span>
          <span className="text-amber-100 font-sans font-medium">{feature}</span>
        </div>
        <p className="text-slate-400 font-sans text-xs">{description}</p>
      </div>
    </div>
  );
}
