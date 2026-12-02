import { describe, it, expect } from 'vitest';
import { parseTrainsFromCsv, exportTrainsToCsv } from '../utils/csvParser';
import { parseScenarioFromJson, exportScenarioToJson } from '../utils/jsonParser';
import { trainService } from '../services/trainService';

describe('CSV Parser and Validator', () => {
  it('parses valid CSV text into train records', () => {
    const csv = `train_number,train_name,category,origin,destination,priority,departure_time,arrival_time,track_section,direction
12001,Shatabdi Express,Express,NDLS,CNB,High,06:00,10:30,SEC-NDLS-GZB-UP,UP
14217,Unchahar Express,Passenger,CNB,NDLS,Medium,05:30,14:15,SEC-GZB-CNB-DN,DN`;

    const { validTrains, errors } = parseTrainsFromCsv(csv);
    expect(errors.length).toBe(0);
    expect(validTrains.length).toBe(2);
    expect(validTrains[0].train_number).toBe('12001');
    expect(validTrains[0].category).toBe('Express');
    expect(validTrains[1].train_number).toBe('14217');
    expect(validTrains[1].direction).toBe('DN');
  });

  it('rejects duplicate train numbers in CSV', () => {
    const csv = `train_number,train_name,category,origin,destination,priority,departure_time,arrival_time,track_section,direction
12001,Shatabdi Express,Express,NDLS,CNB,High,06:00,10:30,SEC-NDLS-GZB-UP,UP
12001,Duplicate Shatabdi,Express,NDLS,CNB,High,08:00,12:30,SEC-NDLS-GZB-UP,UP`;

    const { validTrains, errors } = parseTrainsFromCsv(csv);
    expect(validTrains.length).toBe(1);
    expect(errors.length).toBe(1);
    expect(errors[0].message).toContain("Duplicate train_number '12001'");
  });

  it('rejects invalid time formats', () => {
    const csv = `train_number,train_name,category,origin,destination,priority,departure_time,arrival_time,track_section,direction
12001,Shatabdi Express,Express,NDLS,CNB,High,25:00,10:30,SEC-NDLS-GZB-UP,UP`;

    const { validTrains, errors } = parseTrainsFromCsv(csv);
    expect(validTrains.length).toBe(0);
    expect(errors.length).toBe(1);
    expect(errors[0].message).toContain('invalid departure_time');
  });

  it('serializes trains to CSV and parses them back losslessly', () => {
    const initialTrains = [
      {
        train_number: '22436',
        train_name: 'Vande Bharat Exp',
        category: 'Express',
        origin: 'NDLS',
        destination: 'CNB',
        priority: 'High',
        departure_time: '06:00',
        arrival_time: '14:00',
        track_section: 'SEC-NDLS-GZB-UP',
        direction: 'UP'
      }
    ];

    const csvOutput = exportTrainsToCsv(initialTrains);
    const { validTrains, errors } = parseTrainsFromCsv(csvOutput);
    expect(errors.length).toBe(0);
    expect(validTrains.length).toBe(1);
    expect(validTrains[0].train_number).toBe('22436');
  });
});

describe('JSON Parser and Validator', () => {
  it('parses valid scenario JSON', () => {
    const json = JSON.stringify({
      name: 'Custom Test Scenario',
      trains: [
        {
          train_number: '12423',
          train_name: 'Rajdhani Express',
          category: 'Express',
          origin: 'NDLS',
          destination: 'CNB',
          priority: 'High',
          departure_time: '16:55',
          arrival_time: '20:45',
          track_section: 'SEC-NDLS-GZB-UP',
          direction: 'UP'
        }
      ]
    });

    const { validScenario, errors } = parseScenarioFromJson(json);
    expect(errors.length).toBe(0);
    expect(validScenario).not.toBeNull();
    expect(validScenario.name).toBe('Custom Test Scenario');
    expect(validScenario.trains.length).toBe(1);
  });

  it('rejects invalid scenario JSON missing trains array', () => {
    const json = JSON.stringify({ name: 'Invalid Scenario' });
    const { validScenario, errors } = parseScenarioFromJson(json);
    expect(validScenario).toBeNull();
    expect(errors).toContain('Scenario must contain a "trains" array');
  });
});

describe('trainService filtering and sorting', () => {
  const trains = [
    { train_number: '12001', train_name: 'Shatabdi', category: 'Express', priority: 'High', departure_time: '06:00', direction: 'UP' },
    { train_number: '64581', train_name: 'MEMU Commuter', category: 'Passenger', priority: 'Low', departure_time: '09:15', direction: 'UP' },
    { train_number: 'FR-801', train_name: 'Container Rake', category: 'Freight', priority: 'Low', departure_time: '01:30', direction: 'DN' }
  ];

  it('filters by category', () => {
    const result = trainService.filterAndSortTrains(trains, { category: 'Express' });
    expect(result.length).toBe(1);
    expect(result[0].train_number).toBe('12001');
  });

  it('filters by direction', () => {
    const result = trainService.filterAndSortTrains(trains, { direction: 'DN' });
    expect(result.length).toBe(1);
    expect(result[0].train_number).toBe('FR-801');
  });

  it('searches by train number or name', () => {
    const result = trainService.filterAndSortTrains(trains, { search: 'memu' });
    expect(result.length).toBe(1);
    expect(result[0].train_number).toBe('64581');
  });

  it('sorts by departure_time ascending', () => {
    const result = trainService.filterAndSortTrains(trains, { sortBy: 'departure_time', sortOrder: 'asc' });
    expect(result[0].train_number).toBe('FR-801'); // 01:30
    expect(result[1].train_number).toBe('12001');  // 06:00
    expect(result[2].train_number).toBe('64581');  // 09:15
  });
});
