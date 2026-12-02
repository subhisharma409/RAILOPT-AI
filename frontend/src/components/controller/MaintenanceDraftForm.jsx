import React, { useState, useEffect } from 'react';
import { Wrench, Play, Save, RotateCcw, AlertTriangle, Clock } from 'lucide-react';
import Button from '../common/Button';
import { TRACK_SECTIONS } from '../../services/trackSectionService';
import { MAINTENANCE_TYPES, PRIORITIES } from '../../services/maintenanceBlockService';
import { calculateDurationMinutes, timeToMinutes, formatDuration } from '../../utils/timeUtils';

export default function MaintenanceDraftForm({
  draftToEdit,
  onSaveDraft,
  onEvaluate,
  onReset
}) {
  const [formData, setFormData] = useState({
    title: '',
    block_code: '',
    track_section_id: 'SEC-NDLS-GZB-UP',
    direction: 'UP',
    maintenance_type: 'Ballast Tamping',
    start_time: '01:00',
    end_time: '04:00',
    requested_duration_minutes: 180,
    priority: 'High',
    preferred_alternative: 'LOOP-GZB-01',
    description: '',
    notes: ''
  });

  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (draftToEdit) {
      setFormData({
        id: draftToEdit.id,
        title: draftToEdit.title || '',
        block_code: draftToEdit.block_code || '',
        track_section_id: draftToEdit.track_section_id || 'SEC-NDLS-GZB-UP',
        direction: draftToEdit.direction || 'UP',
        maintenance_type: draftToEdit.maintenance_type || 'Ballast Tamping',
        start_time: draftToEdit.start_time || '01:00',
        end_time: draftToEdit.end_time || '04:00',
        requested_duration_minutes: draftToEdit.requested_duration_minutes || 180,
        priority: draftToEdit.priority || 'High',
        preferred_alternative: draftToEdit.preferred_alternative || 'LOOP-GZB-01',
        description: draftToEdit.description || '',
        notes: draftToEdit.notes || ''
      });
    }
  }, [draftToEdit]);

  // Recalculate duration whenever start or end time changes
  const handleTimeChange = (field, val) => {
    const updated = { ...formData, [field]: val };
    const dur = calculateDurationMinutes(updated.start_time, updated.end_time);
    if (dur > 0) {
      updated.requested_duration_minutes = dur;
    }
    setFormData(updated);
  };

  const validate = () => {
    const errs = {};
    if (!formData.title.trim()) {
      errs.title = 'Maintenance title is required';
    }
    if (!formData.start_time || timeToMinutes(formData.start_time) === null) {
      errs.start_time = 'Invalid start time (HH:MM)';
    }
    if (!formData.end_time || timeToMinutes(formData.end_time) === null) {
      errs.end_time = 'Invalid end time (HH:MM)';
    }
    const dur = calculateDurationMinutes(formData.start_time, formData.end_time);
    if (dur <= 0) {
      errs.duration = 'End time must differ from start time';
    }
    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSave = (e) => {
    e.preventDefault();
    if (!validate()) return;
    onSaveDraft(formData);
  };

  const handleEvaluate = (e) => {
    e.preventDefault();
    if (!validate()) return;
    const saved = onSaveDraft(formData);
    if (onEvaluate) {
      onEvaluate(saved || formData);
    }
  };

  const computedDuration = calculateDurationMinutes(formData.start_time, formData.end_time);

  return (
    <div className="bg-[#111a2e] border border-[#20304f] rounded-lg p-5 shadow-md flex flex-col font-mono text-sm">
      <div className="flex items-center justify-between pb-3 mb-4 border-b border-[#20304f]">
        <div className="flex items-center gap-2 text-rail-amber font-semibold">
          <Wrench className="w-5 h-5" />
          <span>BLOCK DRAFT SPECIFICATION</span>
        </div>
        <div className="flex items-center gap-2 text-xs text-gray-400">
          <Clock className="w-4 h-4 text-cyan-400" />
          <span>WINDOW DURATION: <strong className="text-white">{formatDuration(computedDuration)}</strong></span>
        </div>
      </div>

      <form className="space-y-4">
        {/* Title and Block Code */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="md:col-span-2">
            <label className="block text-xs text-gray-400 mb-1">MAINTENANCE TITLE *</label>
            <input
              type="text"
              placeholder="e.g. Deep Ballast Tamping Kilometers 14-19"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber"
            />
            {errors.title && <span className="text-xs text-rose-400 mt-0.5 block">{errors.title}</span>}
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1">BLOCK CODE</label>
            <input
              type="text"
              placeholder="BLK-AUTO-GEN"
              value={formData.block_code}
              onChange={(e) => setFormData({ ...formData, block_code: e.target.value })}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-300 focus:outline-none focus:border-rail-amber"
            />
          </div>
        </div>

        {/* Track Section, Direction, Maintenance Type */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs text-gray-400 mb-1">CORRIDOR TRACK SECTION *</label>
            <select
              value={formData.track_section_id}
              onChange={(e) => setFormData({ ...formData, track_section_id: e.target.value })}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber"
            >
              {TRACK_SECTIONS.map((sec) => (
                <option key={sec.id} value={sec.id}>
                  {sec.code} - {sec.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1">DIRECTION</label>
            <select
              value={formData.direction}
              onChange={(e) => setFormData({ ...formData, direction: e.target.value })}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber"
            >
              <option value="UP">UP Track (Outbound)</option>
              <option value="DN">DN Track (Inbound)</option>
              <option value="BOTH">Both Lines (Full Possession)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1">ACTIVITY TYPE</label>
            <select
              value={formData.maintenance_type}
              onChange={(e) => setFormData({ ...formData, maintenance_type: e.target.value })}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber"
            >
              {MAINTENANCE_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Start Time, End Time, Priority, Loop Option */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs text-gray-400 mb-1">START TIME (HH:MM) *</label>
            <input
              type="text"
              value={formData.start_time}
              onChange={(e) => handleTimeChange('start_time', e.target.value)}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber"
            />
            {errors.start_time && <span className="text-xs text-rose-400 mt-0.5 block">{errors.start_time}</span>}
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1">END TIME (HH:MM) *</label>
            <input
              type="text"
              value={formData.end_time}
              onChange={(e) => handleTimeChange('end_time', e.target.value)}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber"
            />
            {errors.end_time && <span className="text-xs text-rose-400 mt-0.5 block">{errors.end_time}</span>}
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1">REQUESTED DURATION</label>
            <input
              type="number"
              value={formData.requested_duration_minutes}
              onChange={(e) => setFormData({ ...formData, requested_duration_minutes: parseInt(e.target.value, 10) || 0 })}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber"
            />
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1">DRAFT PRIORITY</label>
            <select
              value={formData.priority}
              onChange={(e) => setFormData({ ...formData, priority: e.target.value })}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber"
            >
              {PRIORITIES.map((pri) => (
                <option key={pri} value={pri}>
                  {pri}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Operational Description & Notes */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs text-gray-400 mb-1">SCOPE & EQUIPMENT DESCRIPTION</label>
            <textarea
              rows={2}
              placeholder="e.g. Mechanized tamping machine and ballast regulator on UP line..."
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber resize-none"
            />
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1">DISPATCHER NOTES / INTERLOCKING REMARKS</label>
            <textarea
              rows={2}
              placeholder="e.g. Requires coordination with Ghaziabad Station Master for loop siding hold..."
              value={formData.notes}
              onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-rail-amber resize-none"
            />
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex flex-wrap items-center justify-end gap-3 pt-3 border-t border-[#20304f]">
          {onReset && (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={onReset}
              className="flex items-center gap-1.5 text-xs text-gray-400"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Reset Draft</span>
            </Button>
          )}

          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleSave}
            className="flex items-center gap-1.5 text-xs"
          >
            <Save className="w-3.5 h-3.5 text-blue-400" />
            <span>Save Draft</span>
          </Button>

          <Button
            type="button"
            variant="primary"
            size="sm"
            onClick={handleEvaluate}
            className="flex items-center gap-1.5 text-xs"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            <span>Evaluate Feasibility</span>
          </Button>
        </div>
      </form>
    </div>
  );
}
