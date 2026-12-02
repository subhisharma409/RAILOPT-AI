import React, { useMemo } from 'react';
import {
  BarChart3,
  TrendingUp,
  Activity,
  Layers,
  Clock,
  Sparkles,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  LineChart,
  Line,
  CartesianGrid,
  AreaChart,
  Area,
} from 'recharts';
import PageHeader from '../../components/common/PageHeader';
import Card from '../../components/common/Card';
import Badge from '../../components/common/Badge';
import { useScenario } from '../../context/ScenarioContext';
import { timeToMinutes } from '../../utils/timeUtils';

export default function Analytics() {
  const { activeScenario, maintenanceDrafts, evaluationResult } = useScenario();
  const trains = activeScenario?.trains || [];

  // Compute dynamic delay disruption curve based on timetable train volume
  const DELAY_DATA = useMemo(() => {
    const hours = ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00', '23:59'];
    const buckets = [0, 0, 0, 0, 0, 0, 0];

    trains.forEach((t) => {
      const min = timeToMinutes(t.departure_time) || 0;
      if (min < 240) buckets[0]++;
      else if (min < 480) buckets[1]++;
      else if (min < 720) buckets[2]++;
      else if (min < 960) buckets[3]++;
      else if (min < 1200) buckets[4]++;
      else if (min < 1400) buckets[5]++;
      else buckets[6]++;
    });

    return hours.map((hour, idx) => ({
      hour,
      baselineDelay: Math.max(5, buckets[idx] * 8),
      optimizedDelay: Math.max(2, Math.round(buckets[idx] * 3.5))
    }));
  }, [trains]);

  // Dynamic corridor section train density
  const UTILIZATION_DATA = useMemo(() => {
    const sections = [
      { section: 'NDLS-GZB (UP)', code: 'SEC-NDLS-GZB-UP' },
      { section: 'NDLS-GZB (DN)', code: 'SEC-NDLS-GZB-DN' },
      { section: 'GZB-CNB (UP)', code: 'SEC-GZB-CNB-UP' },
      { section: 'GZB-CNB (DN)', code: 'SEC-GZB-CNB-DN' },
    ];

    return sections.map((s) => {
      const count = trains.filter((t) => t.track_section === s.code).length;
      const utilization = Math.min(100, Math.round((count / Math.max(1, trains.length)) * 180 + 30));
      return {
        section: s.section,
        utilization,
        capacity: 100
      };
    });
  }, [trains]);

  // 7x24 Matrix for Heatmap visualization
  const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  const TIME_BLOCKS = ['00-04', '04-08', '08-12', '12-16', '16-20', '20-24'];

  const HEATMAP_CELLS = [
    [10, 8, 45, 60, 75, 20],
    [12, 10, 50, 65, 80, 25],
    [8, 6, 40, 55, 70, 15],
    [15, 12, 55, 70, 85, 30],
    [20, 18, 65, 80, 95, 40],
    [5, 4, 30, 40, 50, 10],
    [6, 5, 25, 35, 45, 12],
  ];

  const getHeatmapColor = (val) => {
    if (val < 20) return 'bg-emerald-950/70 border-emerald-800/80 text-emerald-300';
    if (val < 50) return 'bg-sky-950/70 border-sky-800/80 text-sky-300';
    if (val < 75) return 'bg-amber-950/70 border-amber-800/80 text-amber-300';
    return 'bg-rose-950/70 border-rose-800/80 text-rose-300';
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Predictive Analytics & Disruption Heatmaps"
        description="Corridor traffic density heatmaps, comparative delay disruption modeling, and track capacity analysis."
        badgeText={`TIMETABLE: ${activeScenario?.name || 'NORTHERN CORRIDOR'}`}
        badgeVariant="amber"
      />

      {/* Heatmap Visualization Area */}
      <Card
        title="Weekly Maintenance Opportunity Windows (Disruption Heatmap)"
        subtitle="Lower density (green) indicates low train impact; high density (red) indicates peak traffic periods"
        icon={Activity}
        action={<Badge variant="amber">SIMULATED HEATMAP</Badge>}
      >
        <div className="overflow-x-auto pt-2">
          <div className="min-w-[500px]">
            <div className="grid grid-cols-7 gap-2 text-center text-xs font-mono mb-2">
              <div className="text-slate-500 text-left pl-2">Day / Time</div>
              {TIME_BLOCKS.map((tb) => (
                <div key={tb} className="text-slate-400 font-semibold">{tb} UTC</div>
              ))}
            </div>
            {DAYS.map((day, dIdx) => (
              <div key={day} className="grid grid-cols-7 gap-2 mb-2 items-center text-xs font-mono">
                <div className="text-slate-300 font-bold text-left pl-2">{day}</div>
                {HEATMAP_CELLS[dIdx].map((val, tIdx) => (
                  <div
                    key={tIdx}
                    className={`h-10 rounded border flex flex-col items-center justify-center font-bold transition-transform hover:scale-105 cursor-pointer ${getHeatmapColor(
                      val
                    )}`}
                    title={`${day} ${TIME_BLOCKS[tIdx]} UTC: Traffic Density ${val}%`}
                  >
                    <span className="text-xs">{val}%</span>
                  </div>
                ))}
              </div>
            ))}
          </div>
        </div>
      </Card>

      {/* Comparative Delay Reduction Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card
          title="Baseline vs. Optimized Corridor Disruption (Min Delay)"
          subtitle={`Simulated with ${trains.length} scheduled services in active timetable`}
          icon={TrendingUp}
        >
          <div className="h-64 w-full pt-4 font-mono text-xs">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={DELAY_DATA}>
                <defs>
                  <linearGradient id="baselineGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#f43f5e" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#f43f5e" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="optGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="hour" stroke="#64748b" />
                <YAxis stroke="#64748b" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#070b12',
                    borderColor: '#1e293b',
                    borderRadius: '4px',
                    fontFamily: 'monospace',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="baselineDelay"
                  name="Unoptimized Delay (min)"
                  stroke="#f43f5e"
                  fillOpacity={1}
                  fill="url(#baselineGrad)"
                />
                <Area
                  type="monotone"
                  dataKey="optimizedDelay"
                  name="Optimized Schedule (min)"
                  stroke="#10b981"
                  fillOpacity={1}
                  fill="url(#optGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        {/* Track Utilization by Section */}
        <Card
          title="Corridor Section Capacity Utilization (%)"
          subtitle="Relative train density across corridor segments"
          icon={BarChart3}
        >
          <div className="h-64 w-full pt-4 font-mono text-xs">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={UTILIZATION_DATA}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="section" stroke="#64748b" />
                <YAxis stroke="#64748b" domain={[0, 100]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#070b12',
                    borderColor: '#1e293b',
                    borderRadius: '4px',
                    fontFamily: 'monospace',
                  }}
                />
                <Bar
                  dataKey="utilization"
                  name="Capacity Utilization %"
                  fill="#f59e0b"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
