import React, { useState, useMemo } from 'react';
import { Search, Filter, Plus, Edit2, Trash2, ArrowUpDown, ArrowUp, ArrowDown, Train, Layers } from 'lucide-react';
import Button from '../common/Button';
import Badge from '../common/Badge';
import { trainService } from '../../services/trainService';
import { TRACK_SECTIONS } from '../../services/trackSectionService';

export default function TimetableTable({
  trains = [],
  onAddTrain,
  onEditTrain,
  onDeleteTrain
}) {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('ALL');
  const [direction, setDirection] = useState('ALL');
  const [priority, setPriority] = useState('ALL');
  const [trackSection, setTrackSection] = useState('ALL');
  const [sortBy, setSortBy] = useState('departure_time');
  const [sortOrder, setSortOrder] = useState('asc');

  // Filter & sort trains
  const filteredTrains = useMemo(() => {
    return trainService.filterAndSortTrains(trains, {
      search,
      category,
      direction,
      priority,
      trackSection,
      sortBy,
      sortOrder
    });
  }, [trains, search, category, direction, priority, trackSection, sortBy, sortOrder]);

  const stats = useMemo(() => trainService.getTrainStats(trains), [trains]);

  const handleSort = (field) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(field);
      setSortOrder('asc');
    }
  };

  const renderSortIcon = (field) => {
    if (sortBy !== field) return <ArrowUpDown className="w-3 h-3 text-gray-500 opacity-60" />;
    return sortOrder === 'asc'
      ? <ArrowUp className="w-3 h-3 text-rail-amber" />
      : <ArrowDown className="w-3 h-3 text-rail-amber" />;
  };

  const getPriorityBadgeVariant = (pri) => {
    switch (pri) {
      case 'High': return 'danger';
      case 'Medium': return 'warning';
      case 'Low': return 'default';
      default: return 'default';
    }
  };

  const getCategoryBadgeVariant = (cat) => {
    switch (cat) {
      case 'Express': return 'info';
      case 'Passenger': return 'success';
      case 'Freight': return 'warning';
      case 'Special': return 'danger';
      default: return 'default';
    }
  };

  return (
    <div className="bg-[#111a2e] border border-[#20304f] rounded-lg shadow-md overflow-hidden flex flex-col">
      {/* Top Controls: Search & Filters */}
      <div className="p-4 border-b border-[#20304f] bg-[#0c1322] space-y-3">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          {/* Search Box */}
          <div className="relative flex-1 max-w-md">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-gray-400" />
            <input
              type="text"
              placeholder="Search train by number or name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 bg-[#0b1220] border border-[#20304f] rounded text-xs text-gray-200 placeholder-gray-500 focus:outline-none focus:border-rail-amber font-mono"
            />
          </div>

          {/* Quick Metrics & Add Train Button */}
          <div className="flex items-center gap-3">
            <div className="hidden sm:flex items-center gap-2 text-xs font-mono text-gray-400">
              <span>SHOWING: <strong className="text-gray-200">{filteredTrains.length}</strong> / {trains.length}</span>
            </div>
            {onAddTrain && (
              <Button
                variant="primary"
                size="sm"
                onClick={onAddTrain}
                className="flex items-center gap-1.5 text-xs font-mono"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Add Train</span>
              </Button>
            )}
          </div>
        </div>

        {/* Filter Dropdowns Bar */}
        <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[#1a2640] text-xs font-mono">
          <div className="flex items-center gap-1 text-gray-400 mr-1">
            <Filter className="w-3.5 h-3.5 text-rail-amber" />
            <span>FILTERS:</span>
          </div>

          {/* Category */}
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="bg-[#0b1220] border border-[#20304f] rounded px-2 py-1 text-gray-300 text-xs focus:outline-none focus:border-rail-amber"
          >
            <option value="ALL">All Categories ({stats.total})</option>
            <option value="Express">Express ({stats.express})</option>
            <option value="Passenger">Passenger ({stats.passenger})</option>
            <option value="Freight">Freight ({stats.freight})</option>
            <option value="Special">Special ({stats.special})</option>
          </select>

          {/* Direction */}
          <select
            value={direction}
            onChange={(e) => setDirection(e.target.value)}
            className="bg-[#0b1220] border border-[#20304f] rounded px-2 py-1 text-gray-300 text-xs focus:outline-none focus:border-rail-amber"
          >
            <option value="ALL">All Directions</option>
            <option value="UP">UP Only</option>
            <option value="DN">DN Only</option>
          </select>

          {/* Priority */}
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value)}
            className="bg-[#0b1220] border border-[#20304f] rounded px-2 py-1 text-gray-300 text-xs focus:outline-none focus:border-rail-amber"
          >
            <option value="ALL">All Priorities</option>
            <option value="High">High ({stats.highPriority})</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>

          {/* Track Section */}
          <select
            value={trackSection}
            onChange={(e) => setTrackSection(e.target.value)}
            className="bg-[#0b1220] border border-[#20304f] rounded px-2 py-1 text-gray-300 text-xs focus:outline-none focus:border-rail-amber"
          >
            <option value="ALL">All Track Sections</option>
            {TRACK_SECTIONS.map((sec) => (
              <option key={sec.id} value={sec.id}>
                {sec.code}
              </option>
            ))}
          </select>

          {(search || category !== 'ALL' || direction !== 'ALL' || priority !== 'ALL' || trackSection !== 'ALL') && (
            <button
              onClick={() => {
                setSearch('');
                setCategory('ALL');
                setDirection('ALL');
                setPriority('ALL');
                setTrackSection('ALL');
              }}
              className="text-[11px] text-rail-amber hover:underline ml-auto"
            >
              Clear filters
            </button>
          )}
        </div>
      </div>

      {/* Table Content */}
      <div className="overflow-x-auto">
        <table className="w-full text-left font-mono text-xs divide-y divide-[#20304f]">
          <thead className="bg-[#0b1220] text-gray-400 uppercase tracking-wider text-[11px]">
            <tr>
              <th
                onClick={() => handleSort('train_number')}
                className="px-4 py-3 cursor-pointer hover:text-white transition-colors"
              >
                <div className="flex items-center gap-1">
                  <span>TRAIN NO</span>
                  {renderSortIcon('train_number')}
                </div>
              </th>
              <th
                onClick={() => handleSort('train_name')}
                className="px-4 py-3 cursor-pointer hover:text-white transition-colors"
              >
                <div className="flex items-center gap-1">
                  <span>TRAIN NAME</span>
                  {renderSortIcon('train_name')}
                </div>
              </th>
              <th className="px-4 py-3">CATEGORY</th>
              <th
                onClick={() => handleSort('priority')}
                className="px-4 py-3 cursor-pointer hover:text-white transition-colors"
              >
                <div className="flex items-center gap-1">
                  <span>PRIORITY</span>
                  {renderSortIcon('priority')}
                </div>
              </th>
              <th className="px-4 py-3">ORIGIN &rarr; DEST</th>
              <th
                onClick={() => handleSort('departure_time')}
                className="px-4 py-3 cursor-pointer hover:text-white transition-colors"
              >
                <div className="flex items-center gap-1">
                  <span>DEP (UTC)</span>
                  {renderSortIcon('departure_time')}
                </div>
              </th>
              <th
                onClick={() => handleSort('arrival_time')}
                className="px-4 py-3 cursor-pointer hover:text-white transition-colors"
              >
                <div className="flex items-center gap-1">
                  <span>ARR (UTC)</span>
                  {renderSortIcon('arrival_time')}
                </div>
              </th>
              <th className="px-4 py-3">TRACK SECTION</th>
              <th className="px-4 py-3 text-right">ACTIONS</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1a2640] bg-[#111a2e]">
            {filteredTrains.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-4 py-8 text-center text-gray-500">
                  <div className="flex flex-col items-center justify-center gap-2">
                    <Train className="w-8 h-8 text-gray-600" />
                    <span>No train services match the selected criteria.</span>
                  </div>
                </td>
              </tr>
            ) : (
              filteredTrains.map((train) => (
                <tr
                  key={train.id || train.train_number}
                  className="hover:bg-[#16233f] transition-colors"
                >
                  <td className="px-4 py-2.5 font-bold text-rail-amber">
                    {train.train_number}
                  </td>
                  <td className="px-4 py-2.5 text-gray-200">
                    {train.train_name}
                  </td>
                  <td className="px-4 py-2.5">
                    <Badge variant={getCategoryBadgeVariant(train.category)}>
                      {train.category}
                    </Badge>
                  </td>
                  <td className="px-4 py-2.5">
                    <Badge variant={getPriorityBadgeVariant(train.priority)}>
                      {train.priority}
                    </Badge>
                  </td>
                  <td className="px-4 py-2.5 text-gray-300">
                    {train.origin} &rarr; {train.destination}
                    <span className="text-[10px] text-gray-500 ml-1.5">[{train.direction}]</span>
                  </td>
                  <td className="px-4 py-2.5 text-emerald-400 font-semibold">
                    {train.departure_time}
                  </td>
                  <td className="px-4 py-2.5 text-cyan-400 font-semibold">
                    {train.arrival_time}
                  </td>
                  <td className="px-4 py-2.5 text-gray-400 text-[11px]">
                    {train.track_section}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <div className="flex items-center justify-end gap-1.5">
                      {onEditTrain && (
                        <button
                          onClick={() => onEditTrain(train)}
                          className="p-1 text-gray-400 hover:text-blue-400 transition-colors rounded"
                          title="Edit Train"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                      {onDeleteTrain && (
                        <button
                          onClick={() => {
                            if (window.confirm(`Delete train service ${train.train_number} (${train.train_name})?`)) {
                              onDeleteTrain(train.id || train.train_number);
                            }
                          }}
                          className="p-1 text-gray-400 hover:text-rose-400 transition-colors rounded"
                          title="Delete Train"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
