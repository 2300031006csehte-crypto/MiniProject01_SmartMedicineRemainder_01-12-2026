import { useCallback, useEffect, useState } from 'react';
import { CalendarClock, Check, Clock, SkipForward } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';
import StatusBadge from '../components/common/StatusBadge';
import AppLayout from '../components/layout/AppLayout';
import { extractErrorMessage } from '../services/api';
import { reminderService } from '../services/reminderService';
import { formatFriendlyDateTime, formatFriendlyTime } from '../utils/formatters';

export default function SchedulePage() {
  const [viewTab, setViewTab] = useState('today');
  const [reminders, setReminders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [busyId, setBusyId] = useState(null);
  const [snoozeMinutes, setSnoozeMinutes] = useState(15);

  const loadReminders = useCallback(async () => {
    setLoading(true);
    setErrorMsg('');
    try {
      const data =
        viewTab === 'today'
          ? await reminderService.getTodayReminders()
          : await reminderService.getUpcomingReminders({ limit: 40 });
      setReminders(data);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to load reminders.'));
    } finally {
      setLoading(false);
    }
  }, [viewTab]);

  useEffect(() => {
    loadReminders();
  }, [loadReminders]);

  const handleAction = async (reminderId, action) => {
    setBusyId(reminderId);
    setErrorMsg('');
    setSuccessMsg('');
    try {
      if (action === 'taken') {
        await reminderService.markTaken(reminderId);
        setSuccessMsg('Marked as Taken.');
      } else if (action === 'snooze') {
        await reminderService.snooze(reminderId, snoozeMinutes);
        setSuccessMsg(`Snoozed for ${snoozeMinutes} minutes.`);
      } else if (action === 'skip') {
        await reminderService.skip(reminderId);
        setSuccessMsg('Marked as Skipped.');
      }
      await loadReminders();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not update reminder.'));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl sm:text-4xl font-extrabold">Medicine Schedule</h1>
            <p className="mt-1 text-lg text-[#50607A]">
              Check what is due today and mark each dose with one tap.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <label htmlFor="snooze-duration" className="text-base font-bold">
              Snooze length:
            </label>
            <select
              id="snooze-duration"
              value={snoozeMinutes}
              onChange={(e) => setSnoozeMinutes(Number(e.target.value))}
              className="rounded-2xl border-2 border-[#D8D2F4] bg-white px-4 py-2.5 text-base font-bold"
            >
              <option value={15}>15 min</option>
              <option value={30}>30 min</option>
              <option value={60}>60 min</option>
            </select>
          </div>
        </div>

        {/* View Tabs */}
        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => setViewTab('today')}
            className={`rounded-2xl px-6 py-3 text-lg font-extrabold ${
              viewTab === 'today'
                ? 'bg-[#A99BEA] text-[#1D273B]'
                : 'bg-white border border-[#D8D2F4] text-[#4B5B73]'
            }`}
          >
            Today&apos;s Reminders
          </button>
          <button
            type="button"
            onClick={() => setViewTab('upcoming')}
            className={`rounded-2xl px-6 py-3 text-lg font-extrabold ${
              viewTab === 'upcoming'
                ? 'bg-[#A99BEA] text-[#1D273B]'
                : 'bg-white border border-[#D8D2F4] text-[#4B5B73]'
            }`}
          >
            Upcoming Reminders
          </button>
        </div>

        <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />
        <AlertBanner type="success" message={successMsg} onDismiss={() => setSuccessMsg('')} />

        {loading ? (
          <LoadingSpinner label="Loading your medicine reminders..." />
        ) : reminders.length === 0 ? (
          <EmptyState
            icon={CalendarClock}
            title="No reminders scheduled"
            description="Add a medicine with daily or weekly times to populate your schedule."
          />
        ) : (
          <div className="space-y-4">
            {reminders.map((rem) => (
              <Card key={rem.id}>
                <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
                  <div>
                    <div className="flex flex-wrap items-center gap-3">
                      <StatusBadge status={rem.status} />
                      <span className="text-lg font-bold text-[#4B3CA7]">
                        {viewTab === 'today'
                          ? formatFriendlyTime(rem.effective_at)
                          : formatFriendlyDateTime(rem.effective_at)}
                      </span>
                      {rem.snoozed_until && (
                        <span className="rounded-full bg-[#FFF3D6] px-3 py-1 text-sm font-bold text-[#7A5200]">
                          Snoozed until {formatFriendlyTime(rem.snoozed_until)}
                        </span>
                      )}
                    </div>
                    <h2 className="mt-2 text-2xl font-extrabold">
                      {rem.medicine_name} — {rem.dosage}
                    </h2>
                    {rem.instructions && (
                      <p className="mt-1 text-lg text-[#50607A]">{rem.instructions}</p>
                    )}
                  </div>

                  {rem.status === 'pending' && (
                    <div className="flex flex-wrap gap-3">
                      <Button
                        variant="success"
                        disabled={busyId === rem.id}
                        onClick={() => handleAction(rem.id, 'taken')}
                      >
                        <Check className="h-5 w-5" aria-hidden="true" />
                        <span>Mark as Taken</span>
                      </Button>
                      <Button
                        variant="secondary"
                        disabled={busyId === rem.id}
                        onClick={() => handleAction(rem.id, 'snooze')}
                      >
                        <Clock className="h-5 w-5" aria-hidden="true" />
                        <span>Snooze {snoozeMinutes}m</span>
                      </Button>
                      <Button
                        variant="outline"
                        disabled={busyId === rem.id}
                        onClick={() => handleAction(rem.id, 'skip')}
                      >
                        <SkipForward className="h-5 w-5" aria-hidden="true" />
                        <span>Skip</span>
                      </Button>
                    </div>
                  )}
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
