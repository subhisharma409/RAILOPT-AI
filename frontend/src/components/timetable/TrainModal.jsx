import React, { useState, useEffect } from 'react';
import { X, Train, AlertTriangle } from 'lucide-react';
import Button from '../common/Button';
import { TRACK_SECTIONS, STATIONS } from '../../services/trackSectionService';
import { timeToMinutes } from '../../utils/timeUtils';

export default function TrainModal({ isOpen, onClose, onSave, trainToEdit, existingTrainNumbers = [] }) {
  const [formData, setFormData] = useState({
    train_number: '',
    train_name: '',
    category: 'Express',
    origin: 'NDLS',
    destination: 'CNB',
    priority: 'High',
    departure_time: '08:00',
    arrival_time: '12:00',
    track_section: 'SEC-NDLS-GZB-UP',
    direction: 'UP'
  });

  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (trainToEdit) {
      setFormData({
        id: trainToEdit.id,
        train_number: trainToEdit.train_number || '',
        train_name: trainToEdit.train_name || '',
        category: trainToEdit.category || 'Express',
        origin: trainToEdit.origin || 'NDLS',
        destination: trainToEdit.destination || 'CNB',
        priority: trainToEdit.priority || 'Medium',
        departure_time: trainToEdit.departure_time || '08:00',
        arrival_time: trainToEdit.arrival_time || '12:00',
        track_section: trainToEdit.track_section || 'SEC-NDLS-GZB-UP',
        direction: trainToEdit.direction || 'UP'
      });
    } else {
      setFormData({
        train_number: '',
        train_name: '',
        category: 'Express',
        origin: 'NDLS',
        destination: 'CNB',
        priority: 'High',
        departure_time: '08:00',
        arrival_time: '12:00',
        track_section: 'SEC-NDLS-GZB-UP',
        direction: 'UP'
      });
    }
    setErrors({});
  }, [trainToEdit, isOpen]);

  if (!isOpen) return null;

  const validate = () => {
    const errs = {};
    if (!formData.train_number.trim()) {
      errs.train_number = 'Train number is required';
    } else if (!trainToEdit && existingTrainNumbers.includes(formData.train_number.trim())) {
      errs.train_number = 'Train number already exists in active scenario';
    }

    if (!formData.train_name.trim()) {
      errs.train_name = 'Train name is required';
    }

    if (!formData.departure_time || timeToMinutes(formData.departure_time) === null) {
      errs.departure_time = 'Invalid departure time (HH:MM in 24h)';
    }

    if (!formData.arrival_time || timeToMinutes(formData.arrival_time) === null) {
      errs.arrival_time = 'Invalid arrival time (HH:MM in 24h)';
    }

    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!validate()) return;
    onSave(formData);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm animate-fadeIn">
      <div className="bg-[#111a2e] border border-[#20304f] rounded-lg shadow-2xl w-full max-w-lg overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#20304f] bg-[#0c1322]">
          <div className="flex items-center gap-2 text-rail-amber font-mono font-semibold">
            <Train className="w-5 h-5" />
            <span>{trainToEdit ? 'EDIT TRAIN SERVICE' : 'ADD TRAIN SERVICE'}</span>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white transition-colors p-1 rounded"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body Form */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4 overflow-y-auto font-mono text-sm">
          {/* Train Number & Name */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-gray-400 mb-1">TRAIN NUMBER *</label>
              <input
                type="text"
                placeholder="e.g. 12003"
                value={formData.train_number}
                onChange={(e) => setFormData({ ...formData, train_number: e.target.value })}
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber"
              />
              {errors.train_number && (
                <span className="text-xs text-rose-400 mt-1 block">{errors.train_number}</span>
              )}
            </div>

            <div>
              <label className="block text-xs text-gray-400 mb-1">TRAIN NAME *</label>
              <input
                type="text"
                placeholder="e.g. Lucknow Shatabdi"
                value={formData.train_name}
                onChange={(e) => setFormData({ ...formData, train_name: e.target.value })}
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber"
              />
              {errors.train_name && (
                <span className="text-xs text-rose-400 mt-1 block">{errors.train_name}</span>
              )}
            </div>
          </div>

          {/* Category & Priority */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-gray-400 mb-1">CATEGORY</label>
              <select
                value={formData.category}
                onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber"
              >
                <option value="Express">Express</option>
                <option value="Passenger">Passenger</option>
                <option value="Freight">Freight</option>
                <option value="Special">Special</option>
              </select>
            </div>

            <div>
              <label className="block text-xs text-gray-400 mb-1">OPERATIONAL PRIORITY</label>
              <select
                value={formData.priority}
                onChange={(e) => setFormData({ ...formData, priority: e.target.value })}
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber"
              >
                <option value="High">High (Express / Mail)</option>
                <option value="Medium">Medium (Commuter / Urgent Goods)</option>
                <option value="Low">Low (Goods / Shunting)</option>
              </select>
            </div>
          </div>

          {/* Origin & Destination */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-gray-400 mb-1">ORIGIN STATION</label>
              <select
                value={formData.origin}
                onChange={(e) => setFormData({ ...formData, origin: e.target.value })}
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber"
              >
                {STATIONS.map((st) => (
                  <option key={st.code} value={st.code}>
                    {st.name} ({st.code})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs text-gray-400 mb-1">DESTINATION STATION</label>
              <select
                value={formData.destination}
                onChange={(e) => setFormData({ ...formData, destination: e.target.value })}
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber"
              >
                {STATIONS.map((st) => (
                  <option key={st.code} value={st.code}>
                    {st.name} ({st.code})
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Departure & Arrival Times */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-gray-400 mb-1">DEPARTURE TIME (HH:MM)</label>
              <input
                type="text"
                placeholder="06:00"
                value={formData.departure_time}
                onChange={(e) => setFormData({ ...formData, departure_time: e.target.value })}
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber"
              />
              {errors.departure_time && (
                <span className="text-xs text-rose-400 mt-1 block">{errors.departure_time}</span>
              )}
            </div>

            <div>
              <label className="block text-xs text-gray-400 mb-1">ARRIVAL TIME (HH:MM)</label>
              <input
                type="text"
                placeholder="10:30"
                value={formData.arrival_time}
                onChange={(e) => setFormData({ ...formData, arrival_time: e.target.value })}
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber"
              />
              {errors.arrival_time && (
                <span className="text-xs text-rose-400 mt-1 block">{errors.arrival_time}</span>
              )}
            </div>
          </div>

          {/* Track Section & Direction */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-gray-400 mb-1">TRACK SECTION</label>
              <select
                value={formData.track_section}
                onChange={(e) => setFormData({ ...formData, track_section: e.target.value })}
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber text-xs"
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
                className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-rail-amber"
              >
                <option value="UP">UP (Outbound / Ascending)</option>
                <option value="DN">DN (Inbound / Descending)</option>
              </select>
            </div>
          </div>

          {/* Footer Action Buttons */}
          <div className="flex items-center justify-end gap-3 pt-4 border-t border-[#20304f]">
            <Button type="button" variant="outline" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              {trainToEdit ? 'Update Service' : 'Add Service'}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
