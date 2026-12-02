import React, { useState } from 'react';
import {
  Network as NetworkIcon,
  MapPin,
  Layers,
  ZoomIn,
  ZoomOut,
  Maximize2,
  Info,
  Train,
} from 'lucide-react';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import Button from '../../components/common/Button';

export default function Network() {
  const [selectedStation, setSelectedStation] = useState('NDLS');

  const STATIONS = [
    { code: 'NDLS', name: 'New Delhi Junction', zone: 'NR', platforms: 16, status: 'NORMAL' },
    { code: 'GZB', name: 'Ghaziabad Junction', zone: 'NR', platforms: 6, status: 'BLOCK_NEARBY' },
    { code: 'ALJN', name: 'Aligarh Junction', zone: 'NCR', platforms: 7, status: 'NORMAL' },
    { code: 'TDL', name: 'Tundla Junction', zone: 'NCR', platforms: 5, status: 'NORMAL' },
    { code: 'CNB', name: 'Kanpur Central', zone: 'NCR', platforms: 10, status: 'NORMAL' },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Railway Network Topology & Schematics"
        description="Corridor track diagram, station nodes, loop-line topologies, and interlocking boundaries."
        badgeText="NETWORK SCHEMATIC"
        badgeVariant="amber"
      />

      {/* Main Map Workspace and Telemetry Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Large Map Workspace */}
        <div className="lg:col-span-3 space-y-4">
          <Card
            title="Northern High-Density Corridor Track Topology"
            subtitle="Schematic diagram (NDLS ⇄ GZB ⇄ ALJN ⇄ TDL ⇄ CNB)"
            icon={NetworkIcon}
            action={
              <div className="flex items-center gap-2">
                <Badge variant="amber" size="xs">
                  DEMO SCHEMATIC MAP
                </Badge>
                <div className="flex items-center border border-railway-border rounded bg-railway-card">
                  <button
                    className="p-1.5 text-slate-400 hover:text-white"
                    title="Zoom in (Visual placeholder)"
                    aria-label="Zoom in"
                  >
                    <ZoomIn className="w-4 h-4" />
                  </button>
                  <button
                    className="p-1.5 text-slate-400 hover:text-white"
                    title="Zoom out (Visual placeholder)"
                    aria-label="Zoom out"
                  >
                    <ZoomOut className="w-4 h-4" />
                  </button>
                  <button
                    className="p-1.5 text-slate-400 hover:text-white"
                    title="Fullscreen schematic (Visual placeholder)"
                    aria-label="Fullscreen schematic"
                  >
                    <Maximize2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            }
          >
            {/* SVG Interactive Railway Schematic Canvas */}
            <div className="relative w-full h-80 sm:h-96 rounded-lg bg-railway-darkest border border-railway-border/80 flex items-center justify-center p-6 overflow-hidden">
              <svg className="w-full h-full" viewBox="0 0 800 300" fill="none">
                {/* Background grid lines */}
                <defs>
                  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
                    <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#16223b" strokeWidth="0.8" />
                  </pattern>
                </defs>
                <rect width="100%" height="100%" fill="url(#grid)" />

                {/* Track lines: UP Main (Green), DOWN Main (with Amber block), Loop lines */}
                {/* UP MAIN Line */}
                <line x1="60" y1="120" x2="740" y2="120" stroke="#10b981" strokeWidth="4" />
                <text x="70" y="105" fill="#10b981" fontSize="10" fontFamily="monospace">UP MAIN (Normal 110 km/h)</text>

                {/* DOWN MAIN Line with Block Section */}
                <line x1="60" y1="180" x2="260" y2="180" stroke="#0284c7" strokeWidth="4" />
                <line x1="260" y1="180" x2="420" y2="180" stroke="#f59e0b" strokeWidth="4" strokeDasharray="8 4" />
                <line x1="420" y1="180" x2="740" y2="180" stroke="#0284c7" strokeWidth="4" />
                <text x="275" y="200" fill="#f59e0b" fontSize="10" fontFamily="monospace">DN MAIN BLOCK (KM 12-28)</text>

                {/* GZB Station Loop Line */}
                <path d="M 200 180 Q 240 230 360 230 Q 400 230 440 180" stroke="#64748b" strokeWidth="2.5" fill="none" />
                <text x="270" y="245" fill="#94a3b8" fontSize="9" fontFamily="monospace">GZB LOOP 1 (Rerouting)</text>

                {/* Station Nodes */}
                {[
                  { x: 100, y: 150, code: 'NDLS', name: 'New Delhi' },
                  { x: 260, y: 150, code: 'GZB', name: 'Ghaziabad' },
                  { x: 420, y: 150, code: 'ALJN', name: 'Aligarh' },
                  { x: 580, y: 150, code: 'TDL', name: 'Tundla' },
                  { x: 700, y: 150, code: 'CNB', name: 'Kanpur' },
                ].map((st) => (
                  <g
                    key={st.code}
                    className="cursor-pointer"
                    onClick={() => setSelectedStation(st.code)}
                  >
                    <circle
                      cx={st.x}
                      cy={st.y}
                      r="10"
                      fill={selectedStation === st.code ? '#f59e0b' : '#1e293b'}
                      stroke={selectedStation === st.code ? '#fff' : '#64748b'}
                      strokeWidth="2.5"
                    />
                    <text
                      x={st.x}
                      y={st.y - 18}
                      textAnchor="middle"
                      fill="#f1f5f9"
                      fontSize="12"
                      fontWeight="bold"
                      fontFamily="monospace"
                    >
                      {st.code}
                    </text>
                    <text
                      x={st.x}
                      y={st.y + 28}
                      textAnchor="middle"
                      fill="#94a3b8"
                      fontSize="9"
                      fontFamily="sans-serif"
                    >
                      {st.name}
                    </text>
                  </g>
                ))}

                {/* Trains in transit */}
                <g transform="translate(180, 114)">
                  <rect width="18" height="12" rx="2" fill="#f59e0b" stroke="#000" strokeWidth="1" />
                  <polygon points="18,114 24,120 18,126" fill="#f59e0b" />
                  <text x="0" y="-4" fill="#f59e0b" fontSize="8" fontFamily="monospace">#12002</text>
                </g>
                <g transform="translate(320, 224)">
                  <rect width="18" height="12" rx="2" fill="#38bdf8" stroke="#000" strokeWidth="1" />
                  <text x="-5" y="-4" fill="#38bdf8" fontSize="8" fontFamily="monospace">#12424 (Loop)</text>
                </g>
              </svg>

              {/* Bottom Canvas Notice */}
              <div className="absolute bottom-2 right-3 text-[10px] text-slate-500 font-mono">
                * Vector schematic visualization for decision support. Not connected to physical interlocking.
              </div>
            </div>

            {/* Schematic Legend */}
            <div className="mt-4 flex flex-wrap items-center justify-between gap-4 p-3 rounded bg-railway-card/40 border border-railway-border/60 text-xs font-mono">
              <div className="flex items-center gap-2">
                <span className="w-4 h-1 bg-emerald-500 rounded" />
                <span className="text-slate-300">Up Main (Normal)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-4 h-1 bg-amber-500 rounded border-dashed" />
                <span className="text-amber-300">Down Main (Planned Block)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-4 h-1 bg-slate-500 rounded" />
                <span className="text-slate-400">Loop / Stabling Line</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-amber-500" />
                <span className="text-slate-300">Station Node Junction</span>
              </div>
            </div>
          </Card>
        </div>

        {/* Selected Track & Station Details Panel */}
        <div className="space-y-6">
          <Card
            title="Station Node Details"
            subtitle={`Inspecting node: ${selectedStation}`}
            icon={MapPin}
          >
            {(() => {
              const st = STATIONS.find((s) => s.code === selectedStation) || STATIONS[0];
              return (
                <div className="space-y-3 font-mono text-xs">
                  <div className="p-2.5 rounded bg-railway-card border border-railway-border">
                    <span className="text-slate-400 text-[11px] block">Full Name:</span>
                    <span className="text-white font-semibold text-sm font-sans">{st.name}</span>
                  </div>
                  <div className="p-2.5 rounded bg-railway-card border border-railway-border">
                    <span className="text-slate-400 text-[11px] block">Railway Zone / Division:</span>
                    <span className="text-slate-200">{st.zone} · Northern Railway</span>
                  </div>
                  <div className="p-2.5 rounded bg-railway-card border border-railway-border">
                    <span className="text-slate-400 text-[11px] block">Passenger Platforms:</span>
                    <span className="text-amber-400 font-semibold">{st.platforms} Platforms</span>
                  </div>
                  <div className="p-2.5 rounded bg-railway-card border border-railway-border">
                    <span className="text-slate-400 text-[11px] block">Current Node Status:</span>
                    <Badge variant={st.status === 'NORMAL' ? 'emerald' : 'amber'} size="xs">
                      {st.status}
                    </Badge>
                  </div>
                </div>
              );
            })()}
          </Card>

          <Card
            title="Topology Controls"
            subtitle="GIS & schematic layers"
            icon={Layers}
          >
            <div className="space-y-2 text-xs font-mono">
              <label className="flex items-center gap-2 p-2 rounded bg-railway-darkest border border-railway-border/60 text-slate-300 cursor-pointer">
                <input type="checkbox" defaultChecked className="accent-amber-500" />
                <span>Show Signal Aspects & Cautious</span>
              </label>
              <label className="flex items-center gap-2 p-2 rounded bg-railway-darkest border border-railway-border/60 text-slate-300 cursor-pointer">
                <input type="checkbox" defaultChecked className="accent-amber-500" />
                <span>Show Active Trains</span>
              </label>
              <label className="flex items-center gap-2 p-2 rounded bg-railway-darkest border border-railway-border/60 text-slate-300 cursor-pointer">
                <input type="checkbox" defaultChecked className="accent-amber-500" />
                <span>Highlight Planned Blocks</span>
              </label>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
