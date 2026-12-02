import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  Bot,
  CalendarClock,
  Check,
  CheckCircle2,
  Clock,
  History,
  Pill,
  PlusCircle,
  SkipForward,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';
import StatusBadge from '../components/common/StatusBadge';
import AppLayout from '../components/layout/AppLayout';
import { useAuth } from '../context/AuthContext';
import { aiService } from '../services/aiService';
import { analyticsService } from '../services/analyticsService';
import { extractErrorMessage } from '../services/api';
import { caregiverService } from '../services/caregiverService';
import { reminderService } from '../services/reminderService';
import { formatFriendlyDateTime, formatFriendlyTime, formatTodayHeader } from '../utils/formatters';

export default function PatientDashboard() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [actionMsg, setActionMsg] = useState('');
  const [summary, setSummary] = useState(null);
  const [upcoming, setUpcoming] = useState([]);
  const [history, setHistory] = useState([]);
  const [insights, setInsights] = useState([]);
  const [pendingLinks, setPendingLinks] = useState([]);
  const [busyId, setBusyId] = useState(null);

  const loadDashboard = useCallback(async () => {
    try {
      setErrorMsg('');
      const [sumData, upcData, histData, insightData, cgLinks] = await Promise.all([
        analyticsService.getAdherenceSummary(),
        reminderService.getUpcomingReminders({ limit: 6 }),
        reminderService.getHistory({ limit: 5 }),
        aiService.getInsights({ limit: 2 }),
        caregiverService.getPatientCaregiverLinks(),
      ]);
      setSummary(sumData);
      setUpcoming(upcData);
      setHistory(histData);
      setInsights(insightData);
      setPendingLinks(cgLinks.filter((l) => l.status === 'pending'));
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not load your dashboard right now.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleReminderAction = async (reminderId, action) => {
    setBusyId(reminderId);
    setActionMsg('');
    setErrorMsg('');
    try {
      if (action === 'taken') {
        await reminderService.markTaken(reminderId);
        setActionMsg('Great job! Medicine marked as taken.');
      } else if (action === 'snooze') {
        await reminderService.snooze(reminderId, 15);
        setActionMsg('Reminder snoozed for 15 minutes.');
      } else if (action === 'skip') {
        await reminderService.skip(reminderId);
        setActionMsg('Dose marked as skipped.');
      }
      await loadDashboard();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not update reminder.'));
    } finally {
      setBusyId(null);
    }
  };

  const handleCaregiverDecision = async (linkId, decision) => {
    try {
      await caregiverService.respondToCaregiverLink(linkId, decision);
      setActionMsg(
        decision === 'accepted'
          ? 'Caregiver access approved.'
          : 'Caregiver request declined.'
      );
      await loadDashboard();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to update caregiver request.'));
    }
  };

  const nextReminder = upcoming.length > 0 ? upcoming[0] : null;

  return (
    <AppLayout>
      <div className="space-y-7">
        {/* Welcome Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <p className="text-base font-bold text-[#5B4BB7]">{formatTodayHeader()}</p>
            <h1 className="mt-1 text-3xl sm:text-4xl font-extrabold text-[#26344A]">
              Hello, {user?.full_name?.split(' ')[0] || 'Friend'}
            </h1>
            <p className="mt-1 text-lg text-[#50607A]">
              Here is your medicine plan and progress for today.
            </p>
          </div>
          <Link to="/medicines/add">
            <Button size="lg">
              <PlusCircle className="h-5 w-5" aria-hidden="true" />
              <span>Add Medicine</span>
            </Button>
          </Link>
        </div>

        <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />
        <AlertBanner type="success" message={actionMsg} onDismiss={() => setActionMsg('')} />

        {/* Pending Caregiver Requests Banner */}
        {pendingLinks.map((link) => (
          <Card key={link.id} className="bg-[#EEF5FF] border-[#A9C9F5]">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
              <div>
                <p className="text-lg font-extrabold text-[#26344A]">
                  Caregiver Request from {link.caregiver_name}
                </p>
                <p className="text-base text-[#46566E]">
                  {link.caregiver_email} ({link.relationship}) would like to monitor your
                  medicine adherence and missed-dose alerts.
                </p>
              </div>
              <div className="flex gap-3">
                <Button
                  size="sm"
                  variant="success"
                  onClick={() => handleCaregiverDecision(link.id, 'accepted')}
                >
                  Approve
                </Button>
                <Button
                  size="sm"
                  variant="danger"
                  onClick={() => handleCaregiverDecision(link.id, 'revoked')}
                >
                  Decline
                </Button>
              </div>
            </div>
          </Card>
        ))}

        {loading ? (
          <LoadingSpinner label="Preparing your MediPal dashboard..." />
        ) : (
          <>
            {/* Prominent Next Medicine Reminder Card */}
            <Card className="bg-gradient-to-br from-[#FFFFFF] via-[#F8F7FF] to-[#EEF5FF] border-2 border-[#A99BEA]">
              <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
                <div>
                  <span className="inline-flex items-center gap-2 rounded-full bg-[#F5DDF0] px-4 py-1.5 text-base font-extrabold text-[#26344A]">
                    <Clock className="h-5 w-5 text-[#5B4BB7]" aria-hidden="true" />
                    Next Medicine Reminder
                  </span>

                  {nextReminder ? (
                    <>
                      <h2 className="mt-4 text-2xl sm:text-3xl font-extrabold text-[#26344A]">
                        {nextReminder.medicine_name} — {nextReminder.dosage}
                      </h2>
                      <p className="mt-2 text-xl font-bold text-[#4B3CA7]">
                        Your next medicine is due at {formatFriendlyTime(nextReminder.effective_at)} (
                        {formatFriendlyDateTime(nextReminder.effective_at)})
                      </p>
                      {nextReminder.instructions && (
                        <p className="mt-2 text-lg text-[#4B5B73]">{nextReminder.instructions}</p>
                      )}
                    </>
                  ) : (
                    <>
                      <h2 className="mt-4 text-2xl font-extrabold text-[#26344A]">
                        All caught up for now
                      </h2>
                      <p className="mt-2 text-lg text-[#4B5B73]">
                        You have no pending medicine reminders coming up right away.
                      </p>
                    </>
                  )}
                </div>

                {nextReminder && (
                  <div className="flex flex-wrap gap-3">
                    <Button
                      variant="success"
                      size="lg"
                      disabled={busyId === nextReminder.id}
                      onClick={() => handleReminderAction(nextReminder.id, 'taken')}
                    >
                      <Check className="h-5 w-5" aria-hidden="true" />
                      <span>Mark as Taken</span>
                    </Button>
                    <Button
                      variant="secondary"
                      size="lg"
                      disabled={busyId === nextReminder.id}
                      onClick={() => handleReminderAction(nextReminder.id, 'snooze')}
                    >
                      <Clock className="h-5 w-5" aria-hidden="true" />
                      <span>Snooze 15m</span>
                    </Button>
                    <Button
                      variant="outline"
                      size="lg"
                      disabled={busyId === nextReminder.id}
                      onClick={() => handleReminderAction(nextReminder.id, 'skip')}
                    >
                      <SkipForward className="h-5 w-5" aria-hidden="true" />
                      <span>Skip</span>
                    </Button>
                  </div>
                )}
              </div>
            </Card>

            {/* Summary Metrics Grid */}
            <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-5">
              <Card>
                <div className="flex items-center gap-3 text-[#5B4BB7]">
                  <Pill className="h-6 w-6" aria-hidden="true" />
                  <span className="text-base font-bold">Active Medicines</span>
                </div>
                <p className="mt-3 text-4xl font-extrabold">{summary?.active_medicines_count ?? 0}</p>
              </Card>

              <Card>
                <div className="flex items-center gap-3 text-[#355A9A]">
                  <CalendarClock className="h-6 w-6" aria-hidden="true" />
                  <span className="text-base font-bold">Upcoming Today</span>
                </div>
                <p className="mt-3 text-4xl font-extrabold">{summary?.pending_today ?? 0}</p>
              </Card>

              <Card>
                <div className="flex items-center gap-3 text-[#165B3A]">
                  <CheckCircle2 className="h-6 w-6" aria-hidden="true" />
                  <span className="text-base font-bold">Taken Today</span>
                </div>
                <p className="mt-3 text-4xl font-extrabold">{summary?.taken_today ?? 0}</p>
              </Card>

              <Card>
                <div className="flex items-center gap-3 text-[#8B1E2B]">
                  <AlertTriangle className="h-6 w-6" aria-hidden="true" />
                  <span className="text-base font-bold">Missed (30d)</span>
                </div>
                <p className="mt-3 text-4xl font-extrabold">{summary?.missed_count ?? 0}</p>
              </Card>

              <Card className="bg-[#EEF5FF]">
                <div className="flex items-center gap-3 text-[#26344A]">
                  <TrendingUp className="h-6 w-6" aria-hidden="true" />
                  <span className="text-base font-bold">Weekly Adherence</span>
                </div>
                <p className="mt-3 text-4xl font-extrabold">
                  {summary?.weekly_adherence_percentage ?? 0}%
                </p>
              </Card>
            </div>

            {/* Quick Actions */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Link to="/medicines/add">
                <Card className="hover:border-[#A99BEA] transition-colors flex items-center gap-4">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EEF5FF]">
                    <PlusCircle className="h-6 w-6 text-[#355A9A]" aria-hidden="true" />
                  </div>
                  <span className="text-lg font-extrabold">Add Medicine</span>
                </Card>
              </Link>
              <Link to="/schedule">
                <Card className="hover:border-[#A99BEA] transition-colors flex items-center gap-4">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#F5DDF0]">
                    <CalendarClock className="h-6 w-6 text-[#6B2D5C]" aria-hidden="true" />
                  </div>
                  <span className="text-lg font-extrabold">View Schedule</span>
                </Card>
              </Link>
              <Link to="/history">
                <Card className="hover:border-[#A99BEA] transition-colors flex items-center gap-4">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#DCF5E7]">
                    <History className="h-6 w-6 text-[#165B3A]" aria-hidden="true" />
                  </div>
                  <span className="text-lg font-extrabold">Medicine History</span>
                </Card>
              </Link>
              <Link to="/ai-assistant">
                <Card className="hover:border-[#A99BEA] transition-colors flex items-center gap-4">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#E9E4FA]">
                    <Bot className="h-6 w-6 text-[#4B3CA7]" aria-hidden="true" />
                  </div>
                  <span className="text-lg font-extrabold">Ask AI Assistant</span>
                </Card>
              </Link>
            </div>

            {/* Recent Activity + AI Insights */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <div className="flex items-center justify-between">
                  <h2 className="text-2xl font-extrabold">Recent Medicine Activity</h2>
                  <Link to="/history" className="text-base font-bold text-[#4B3CA7] hover:underline">
                    See all
                  </Link>
                </div>
                {history.length === 0 ? (
                  <div className="mt-5">
                    <EmptyState
                      icon={History}
                      title="No medicine logs yet"
                      description="Once you take, skip, or snooze a scheduled dose, your activity will appear here."
                    />
                  </div>
                ) : (
                  <ul className="mt-5 space-y-3">
                    {history.map((item) => (
                      <li
                        key={item.id}
                        className="flex items-center justify-between rounded-2xl bg-[#F8F7FF] p-4 border border-[#E5E1F8]"
                      >
                        <div>
                          <p className="text-lg font-bold">
                            {item.medicine_name} ({item.dosage})
                          </p>
                          <p className="text-base text-[#50607A]">
                            {formatFriendlyDateTime(item.action_time)}
                          </p>
                        </div>
                        <StatusBadge status={item.action} />
                      </li>
                    ))}
                  </ul>
                )}
              </Card>

              <Card className="bg-[#EEF5FF]/70">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2.5">
                    <Sparkles className="h-6 w-6 text-[#5B4BB7]" aria-hidden="true" />
                    <h2 className="text-2xl font-extrabold">AI Adherence Insights</h2>
                  </div>
                  <Link
                    to="/ai-assistant"
                    className="text-base font-bold text-[#4B3CA7] hover:underline"
                  >
                    Open Assistant
                  </Link>
                </div>

                {insights.length === 0 ? (
                  <div className="mt-5 rounded-2xl bg-white p-6 border border-[#D8D2F4]">
                    <p className="text-lg text-[#46566E]">
                      Ready for personalized routine insights? Visit the MediPal AI Assistant to
                      generate an analysis of your medication history.
                    </p>
                    <div className="mt-4">
                      <Link to="/ai-assistant">
                        <Button size="sm">Generate AI Insights</Button>
                      </Link>
                    </div>
                  </div>
                ) : (
                  <div className="mt-5 space-y-4">
                    {insights.map((ins) => (
                      <div
                        key={ins.id}
                        className="rounded-2xl bg-white p-5 border border-[#D8D2F4]"
                      >
                        <p className="text-sm font-bold text-[#5B4BB7]">
                          {ins.date_range_start} to {ins.date_range_end}
                        </p>
                        <p className="mt-2 text-lg leading-relaxed text-[#26344A]">
                          {ins.insight_text}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            </div>
          </>
        )}
      </div>
    </AppLayout>
  );
}
