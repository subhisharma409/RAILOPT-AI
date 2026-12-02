import { timeToMinutes } from '../utils/timeUtils';

export const trainService = {
  /**
   * Filters and sorts an array of trains based on query params.
   */
  filterAndSortTrains(trains, {
    search = '',
    category = 'ALL',
    direction = 'ALL',
    priority = 'ALL',
    trackSection = 'ALL',
    sortBy = 'departure_time',
    sortOrder = 'asc'
  } = {}) {
    if (!trains || !Array.isArray(trains)) return [];

    let filtered = trains.filter(train => {
      // Search by train_number or train_name
      if (search.trim()) {
        const q = search.trim().toLowerCase();
        const matchesNumber = train.train_number && train.train_number.toLowerCase().includes(q);
        const matchesName = train.train_name && train.train_name.toLowerCase().includes(q);
        if (!matchesNumber && !matchesName) return false;
      }

      // Category filter
      if (category !== 'ALL' && train.category !== category) {
        return false;
      }

      // Direction filter
      if (direction !== 'ALL' && train.direction !== direction) {
        return false;
      }

      // Priority filter
      if (priority !== 'ALL' && train.priority !== priority) {
        return false;
      }

      // Track section filter
      if (trackSection !== 'ALL' && train.track_section !== trackSection) {
        return false;
      }

      return true;
    });

    // Sorting
    filtered.sort((a, b) => {
      let comparison = 0;
      if (sortBy === 'departure_time' || sortBy === 'arrival_time') {
        const minA = timeToMinutes(a[sortBy]) ?? 0;
        const minB = timeToMinutes(b[sortBy]) ?? 0;
        comparison = minA - minB;
      } else if (sortBy === 'priority') {
        const priorityRank = { High: 3, Medium: 2, Low: 1 };
        comparison = (priorityRank[b.priority] || 0) - (priorityRank[a.priority] || 0);
      } else if (sortBy === 'train_number') {
        comparison = String(a.train_number).localeCompare(String(b.train_number));
      } else {
        comparison = String(a[sortBy] || '').localeCompare(String(b[sortBy] || ''));
      }

      return sortOrder === 'asc' ? comparison : -comparison;
    });

    return filtered;
  },

  /**
   * Computes summary metrics for a given set of trains.
   */
  getTrainStats(trains) {
    if (!trains || !Array.isArray(trains)) {
      return { total: 0, express: 0, passenger: 0, freight: 0, special: 0, highPriority: 0 };
    }

    const stats = {
      total: trains.length,
      express: 0,
      passenger: 0,
      freight: 0,
      special: 0,
      highPriority: 0
    };

    trains.forEach(t => {
      const cat = (t.category || '').toLowerCase();
      if (cat === 'express') stats.express++;
      else if (cat === 'passenger') stats.passenger++;
      else if (cat === 'freight') stats.freight++;
      else if (cat === 'special') stats.special++;

      if (t.priority === 'High') stats.highPriority++;
    });

    return stats;
  }
};
