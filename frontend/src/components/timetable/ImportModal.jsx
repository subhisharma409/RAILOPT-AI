import React, { useState } from 'react';
import { X, Upload, FileText, AlertTriangle, CheckCircle2, Info } from 'lucide-react';
import Button from '../common/Button';
import Badge from '../common/Badge';
import { parseTrainsFromCsv } from '../../utils/csvParser';
import { parseScenarioFromJson } from '../../utils/jsonParser';

export default function ImportModal({ isOpen, onClose, onImportTrains, onImportScenario }) {
  const [fileType, setFileType] = useState('csv'); // 'csv' | 'json'
  const [rawText, setRawText] = useState('');
  const [replaceExisting, setReplaceExisting] = useState(false);
  const [parsedResult, setParsedResult] = useState(null);
  const [fileName, setFileName] = useState('');

  if (!isOpen) return null;

  const handleFileUpload = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setFileName(file.name);
    const isJson = file.name.endsWith('.json');
    const detectedType = isJson ? 'json' : 'csv';
    setFileType(detectedType);

    const reader = new FileReader();
    reader.onload = (event) => {
      const content = event.target.result;
      setRawText(content);
      validateContent(content, detectedType);
    };
    reader.readAsText(file);
  };

  const validateContent = (text, type) => {
    if (type === 'csv') {
      const result = parseTrainsFromCsv(text);
      setParsedResult({
        type: 'csv',
        validTrains: result.validTrains,
        errors: result.errors,
        warnings: result.warnings
      });
    } else {
      const result = parseScenarioFromJson(text);
      setParsedResult({
        type: 'json',
        validScenario: result.validScenario,
        validTrains: result.validScenario ? result.validScenario.trains : [],
        errors: result.errors.map(err => ({ row: 0, message: err })),
        warnings: result.warnings
      });
    }
  };

  const handleTextChange = (e) => {
    const val = e.target.value;
    setRawText(val);
    validateContent(val, fileType);
  };

  const handleConfirmImport = () => {
    if (!parsedResult) return;

    if (parsedResult.type === 'json' && parsedResult.validScenario) {
      if (onImportScenario) {
        onImportScenario(parsedResult.validScenario);
      } else if (onImportTrains) {
        onImportTrains(parsedResult.validTrains, replaceExisting);
      }
    } else if (parsedResult.validTrains && parsedResult.validTrains.length > 0) {
      if (onImportTrains) {
        onImportTrains(parsedResult.validTrains, replaceExisting);
      }
    }

    onClose();
  };

  const canImport = parsedResult && parsedResult.validTrains && parsedResult.validTrains.length > 0 && parsedResult.errors.length === 0;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm animate-fadeIn">
      <div className="bg-[#111a2e] border border-[#20304f] rounded-lg shadow-2xl w-full max-w-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#20304f] bg-[#0c1322]">
          <div className="flex items-center gap-2 text-rail-amber font-mono font-semibold">
            <Upload className="w-5 h-5" />
            <span>IMPORT TIMETABLE / SCENARIO</span>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white transition-colors p-1 rounded"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 space-y-4 overflow-y-auto font-mono text-sm">
          {/* Format selection & file upload */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-[#0b1220] p-3 rounded border border-[#20304f]">
            <div className="flex items-center gap-2">
              <span className="text-xs text-gray-400">FORMAT:</span>
              <button
                type="button"
                onClick={() => {
                  setFileType('csv');
                  if (rawText) validateContent(rawText, 'csv');
                }}
                className={`px-2.5 py-1 text-xs rounded transition-colors ${
                  fileType === 'csv'
                    ? 'bg-rail-amber text-black font-semibold'
                    : 'bg-[#1a2640] text-gray-300 hover:bg-[#20304f]'
                }`}
              >
                CSV Timetable
              </button>
              <button
                type="button"
                onClick={() => {
                  setFileType('json');
                  if (rawText) validateContent(rawText, 'json');
                }}
                className={`px-2.5 py-1 text-xs rounded transition-colors ${
                  fileType === 'json'
                    ? 'bg-rail-amber text-black font-semibold'
                    : 'bg-[#1a2640] text-gray-300 hover:bg-[#20304f]'
                }`}
              >
                JSON Scenario
              </button>
            </div>

            <label className="cursor-pointer inline-flex items-center gap-2 px-3 py-1.5 bg-[#1a2640] hover:bg-[#20304f] border border-[#20304f] rounded text-xs text-gray-200 transition-colors">
              <FileText className="w-3.5 h-3.5 text-rail-amber" />
              <span>{fileName ? fileName : 'Choose File...'}</span>
              <input
                type="file"
                accept=".csv,.json"
                onChange={handleFileUpload}
                className="hidden"
              />
            </label>
          </div>

          {/* Paste Raw Text Area */}
          <div>
            <label className="block text-xs text-gray-400 mb-1">
              PASTE {fileType.toUpperCase()} DATA OR DRAG FILE ABOVE:
            </label>
            <textarea
              rows={5}
              placeholder={
                fileType === 'csv'
                  ? 'train_number,train_name,category,origin,destination,priority,departure_time,arrival_time,track_section,direction\n12001,Shatabdi Express,Express,NDLS,CNB,High,06:00,10:30,SEC-NDLS-GZB-UP,UP'
                  : '{\n  "name": "Custom Scenario",\n  "trains": [...]\n}'
              }
              value={rawText}
              onChange={handleTextChange}
              className="w-full bg-[#0b1220] border border-[#20304f] rounded px-3 py-2 text-xs font-mono text-gray-200 focus:outline-none focus:border-rail-amber resize-none"
            />
          </div>

          {/* Validation Feedback */}
          {parsedResult && (
            <div className="space-y-3">
              {parsedResult.errors.length > 0 ? (
                <div className="bg-rose-950/40 border border-rose-800/60 rounded p-3 text-rose-300 text-xs space-y-1">
                  <div className="flex items-center gap-1.5 font-bold text-rose-400">
                    <AlertTriangle className="w-4 h-4" />
                    <span>VALIDATION ERRORS DETECTED ({parsedResult.errors.length})</span>
                  </div>
                  <ul className="list-disc list-inside space-y-0.5 text-[11px] max-h-28 overflow-y-auto">
                    {parsedResult.errors.map((err, idx) => (
                      <li key={idx}>
                        {err.row > 0 ? `Row ${err.row}: ` : ''}{err.message}
                      </li>
                    ))}
                  </ul>
                </div>
              ) : (
                <div className="bg-emerald-950/40 border border-emerald-800/60 rounded p-3 text-emerald-300 text-xs flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    <span className="font-semibold">
                      Format valid: {parsedResult.validTrains.length} train record(s) ready to import
                    </span>
                  </div>
                  <Badge variant="success">READY</Badge>
                </div>
              )}

              {parsedResult.warnings && parsedResult.warnings.length > 0 && (
                <div className="bg-amber-950/40 border border-amber-800/60 rounded p-2 text-amber-300 text-xs space-y-1">
                  <div className="flex items-center gap-1 font-semibold text-amber-400">
                    <Info className="w-3.5 h-3.5" />
                    <span>Warnings:</span>
                  </div>
                  <ul className="list-disc list-inside text-[11px]">
                    {parsedResult.warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Preview Table of first 3 records */}
              {parsedResult.validTrains.length > 0 && (
                <div className="border border-[#20304f] rounded overflow-hidden">
                  <div className="bg-[#0b1220] px-3 py-1.5 text-xs text-gray-400 font-semibold border-b border-[#20304f]">
                    PREVIEW (FIRST {Math.min(3, parsedResult.validTrains.length)} OF {parsedResult.validTrains.length} TRAINS)
                  </div>
                  <div className="divide-y divide-[#20304f] text-xs">
                    {parsedResult.validTrains.slice(0, 3).map((t, i) => (
                      <div key={i} className="px-3 py-1.5 flex items-center justify-between bg-[#111a2e]">
                        <div>
                          <span className="text-rail-amber font-bold mr-2">{t.train_number}</span>
                          <span className="text-gray-300">{t.train_name}</span>
                          <span className="text-gray-500 text-[11px] ml-2">({t.category})</span>
                        </div>
                        <div className="text-gray-400 text-[11px]">
                          {t.origin} ({t.departure_time}) &rarr; {t.destination} ({t.arrival_time})
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Options */}
          <div className="flex items-center gap-3 pt-2">
            <label className="flex items-center gap-2 cursor-pointer text-xs text-gray-300">
              <input
                type="checkbox"
                checked={replaceExisting}
                onChange={(e) => setReplaceExisting(e.target.checked)}
                className="rounded border-[#20304f] bg-[#0b1220] text-rail-amber focus:ring-0"
              />
              <span>Replace existing trains in active scenario (uncheck to merge/append)</span>
            </label>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 px-6 py-4 border-t border-[#20304f] bg-[#0c1322]">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button
            type="button"
            variant="primary"
            disabled={!canImport}
            onClick={handleConfirmImport}
          >
            Apply Import ({parsedResult?.validTrains?.length || 0})
          </Button>
        </div>
      </div>
    </div>
  );
}
