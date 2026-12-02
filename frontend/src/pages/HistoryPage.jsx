import { useCallback, useEffect, useState } from 'react';
import { History, Search } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Card from '../components/common/Card';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';
import StatusBadge from '../components/common/StatusBadge';
import AppLayout from '../components/layout/AppLayout';
import { extractErrorMessage } from '../services/api';
import { reminderService } from '../services/reminderService';
import { formatFriendlyDateTime } from '../utils/formatters';

function getDateRange(preset) {
  const end = new Date();
  const start = new Date();
  if (preset === 'daily') {
    // today
  } else if (preset === 'weekly') {
    start.setDate(end.getDate() - 6);
  } else if (preset === 'monthly') {
    start.setDate(end.getDate() - 29);
  } else {
    return { start_date: undefined, end_date: undefined };
  }
  return {
    start_date: start.toISOString().slice(0, 10),
    end_date: end.toISOString().slice(0, 10),
  };
}

export default function HistoryPage() {
  const [period, setPeriod] = useState('weekly');
  const [actionFilter, setActionFilter] = useState('all');
  const [search, setSearch] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setErrorMsg('');
    try {
      const presetRange = getDateRange(period);
      const params = {
        action: actionFilter === 'all' ? undefined : actionFilter,
        search: search.trim() || undefined,
        start_date: startDate || presetRange.start_date,
        end_date: endDate || presetRange.end_date,
        limit: 200,
      };
      const data = await reminderService.getHistory(params);
      setLogs(data);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to load medicine intake history.'));
    } finally {
      setLoading(false);
    }
  }, [period, actionFilter, search, startDate, endDate]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl sm:text-4xl font-extrabold">Medicine Intake History</h1>
          <p className="mt-1 text-lg text-[#50607A]">
            Review every taken, missed, skipped, and snoozed dose in a clear timeline.
          </p>
        </div>

        <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />

        {/* Filters */}
        <Card className="p-5 space-y-4">
          <div className="flex flex-wrap gap-2">
            {[
              { key: 'daily', label: 'Today' },
              { key: 'weekly', label: 'Past 7 Days' },
              { key: 'monthly', label: 'Past 30 Days' },
              { key: 'all', label: 'All Time' },
            ].map((p) => (
              <button
                key={p.key}
                type="button"
                onClick={() => {
                  setPeriod(p.key);
                  setStartDate('');
                  setEndDate('');
                }}
                className={`rounded-2xl px-4 py-2.5 text-base font-bold ${
                  period === p.key && !startDate && !endDate
                    ? 'bg-[#A99BEA] text-[#1D273B]'
                    : 'bg-[#EEF5FF] text-[#26344A]'
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <div className="relative md:col-span-2">
              <Search
                className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-[#50607A]"
                aria-hidden="true"
              />
              <label htmlFor="history-search" className="sr-only">
                Search medicine history
              </label>
              <input
                id="history-search"
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search medicine name..."
                className="w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] pl-12 pr-4 py-3 text-lg"
              />
            </div>

            <div>
              <label htmlFor="action-filter" className="sr-only">
                Filter by status
              </label>
              <select
                id="action-filter"
                value={actionFilter}
                onChange={(e) => setActionFilter(e.target.value)}
                className="w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg font-bold"
              >
                <option value="all">All Statuses</option>
                <option value="taken">Taken</option>
                <option value="missed">Missed</option>
                <option value="skipped">Skipped</option>
                <option value="snoozed">Snoozed</option>
              </select>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <input
                type="date"
                aria-label="Start date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full min-w-0 rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-3 py-2.5 text-base"
              />
              <input
                type="date"
                aria-label="End date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full min-w-0 rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-3 py-2.5 text-base"
              />
            </div>
          </div>
        </Card>

        {loading ? (
          <LoadingSpinner label="Loading intake timeline..." />
        ) : logs.length === 0 ? (
          <EmptyState
            icon={History}
            title="No intake records match these filters"
            description="Try selecting a wider date range or clearing your search."
          />
        ) : (
          <div className="space-y-3">
            {logs.map((entry) => (
              <Card key={entry.id} className="p-5">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-3">
                      <StatusBadge status={entry.action} />
                      <span className="text-lg font-extrabold text-[#26344A]">
                        {entry.medicine_name} ({entry.dosage})
                      </span>
                    </div>
                    <p className="mt-1.5 text-base text-[#50607A]">
                      Logged: {formatFriendlyDateTime(entry.action_time)} · Scheduled:{' '}
                      {formatFriendlyDateTime(entry.scheduled_at)}
                    </p>
                    {entry.notes && (
                      <p className="mt-1 text-base text-[#46566E]">Note: {entry.notes}</p>
                    )}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
