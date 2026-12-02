import React, { useState } from 'react';
import { X, Download, FileSpreadsheet, FileCode, Check, Copy } from 'lucide-react';
import Button from '../common/Button';
import { exportTrainsToCsv } from '../../utils/csvParser';
import { exportScenarioToJson } from '../../utils/jsonParser';

export default function ExportModal({ isOpen, onClose, activeScenario }) {
  const [format, setFormat] = useState('csv'); // 'csv' | 'json'
  const [copied, setCopied] = useState(false);

  if (!isOpen || !activeScenario) return null;

  const trains = activeScenario.trains || [];

  const getExportData = () => {
    if (format === 'csv') {
      return exportTrainsToCsv(trains);
    }
    return exportScenarioToJson(activeScenario);
  };

  const handleDownload = () => {
    const data = getExportData();
    const mimeType = format === 'csv' ? 'text/csv;charset=utf-8;' : 'application/json;charset=utf-8;';
    const blob = new Blob([data], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const safeName = (activeScenario.name || 'scenario').toLowerCase().replace(/[^a-z0-9]/g, '-');
    link.href = url;
    link.download = `${safeName}-${Date.now()}.${format}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    onClose();
  };

  const handleCopy = () => {
    const data = getExportData();
    navigator.clipboard.writeText(data);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm animate-fadeIn">
      <div className="bg-[#111a2e] border border-[#20304f] rounded-lg shadow-2xl w-full max-w-md overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#20304f] bg-[#0c1322]">
          <div className="flex items-center gap-2 text-rail-amber font-mono font-semibold">
            <Download className="w-5 h-5" />
            <span>EXPORT TIMETABLE</span>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white transition-colors p-1 rounded"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-4 font-mono text-sm">
          <div className="bg-[#0b1220] p-3 rounded border border-[#20304f] text-xs">
            <div className="text-gray-400">ACTIVE SCENARIO:</div>
            <div className="text-rail-amber font-semibold text-sm mt-0.5">{activeScenario.name}</div>
            <div className="text-gray-400 mt-1">{trains.length} train services ready for export</div>
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-2">CHOOSE EXPORT FORMAT:</label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setFormat('csv')}
                className={`p-3 rounded border flex flex-col items-center gap-1.5 transition-all text-xs ${
                  format === 'csv'
                    ? 'border-rail-amber bg-rail-amber/10 text-rail-amber font-semibold'
                    : 'border-[#20304f] bg-[#0b1220] text-gray-300 hover:border-gray-500'
                }`}
              >
                <FileSpreadsheet className="w-5 h-5" />
                <span>CSV Timetable</span>
                <span className="text-[10px] text-gray-400">Standard spreadsheet</span>
              </button>

              <button
                type="button"
                onClick={() => setFormat('json')}
                className={`p-3 rounded border flex flex-col items-center gap-1.5 transition-all text-xs ${
                  format === 'json'
                    ? 'border-rail-amber bg-rail-amber/10 text-rail-amber font-semibold'
                    : 'border-[#20304f] bg-[#0b1220] text-gray-300 hover:border-gray-500'
                }`}
              >
                <FileCode className="w-5 h-5" />
                <span>JSON Scenario</span>
                <span className="text-[10px] text-gray-400">Full schema & metadata</span>
              </button>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-4 border-t border-[#20304f] bg-[#0c1322]">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={handleCopy}
            className="flex items-center gap-1.5 text-xs text-gray-300"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            <span>{copied ? 'Copied' : 'Copy'}</span>
          </Button>

          <div className="flex items-center gap-2">
            <Button type="button" variant="outline" size="sm" onClick={onClose}>
              Cancel
            </Button>
            <Button
              type="button"
              variant="primary"
              size="sm"
              onClick={handleDownload}
              className="flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download .{format}</span>
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
