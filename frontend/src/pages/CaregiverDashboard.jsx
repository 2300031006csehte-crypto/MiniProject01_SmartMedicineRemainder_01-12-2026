import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  BarChart3,
  CalendarClock,
  Pill,
  Trash2,
  UserPlus,
  Users,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import ConfirmModal from '../components/common/ConfirmModal';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';
import StatusBadge from '../components/common/StatusBadge';
import AppLayout from '../components/layout/AppLayout';
import { useAuth } from '../context/AuthContext';
import { analyticsService } from '../services/analyticsService';
import { extractErrorMessage } from '../services/api';
import { caregiverService } from '../services/caregiverService';
import { medicineService } from '../services/medicineService';
import { reminderService } from '../services/reminderService';
import { formatFriendlyDateTime } from '../utils/formatters';

export default function CaregiverDashboard() {
  const { user } = useAuth();
  const [patients, setPatients] = useState([]);
  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [unlinkTarget, setUnlinkTarget] = useState(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm();

  const loadPatients = useCallback(async () => {
    try {
      setErrorMsg('');
      const list = await caregiverService.getPatients(true);
      setPatients(list);
      const accepted = list.filter((p) => p.link_status === 'accepted');
      if (accepted.length > 0 && !accepted.some((p) => p.patient_id === selectedPatientId)) {
        setSelectedPatientId(accepted[0].patient_id);
      } else if (accepted.length === 0) {
        setSelectedPatientId('');
        setDetail(null);
      }
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to load assigned patients.'));
    } finally {
      setLoading(false);
    }
  }, [selectedPatientId]);

  useEffect(() => {
    loadPatients();
  }, [loadPatients]);

  useEffect(() => {
    if (!selectedPatientId) return;
    let active = true;
    const fetchPatientDetail = async () => {
      setDetailLoading(true);
      try {
        const [prescriptions, upcoming, history, summary, weekly] = await Promise.all([
          medicineService.listPrescriptions({ patient_id: selectedPatientId, status: 'active' }),
          reminderService.getUpcomingReminders({ patient_id: selectedPatientId, limit: 6 }),
          reminderService.getHistory({ patient_id: selectedPatientId, limit: 8 }),
          analyticsService.getAdherenceSummary({ patient_id: selectedPatientId }),
          analyticsService.getWeekly({ patient_id: selectedPatientId }),
        ]);
        if (active) {
          setDetail({ prescriptions, upcoming, history, summary, weekly });
        }
      } catch (err) {
        if (active) {
          setErrorMsg(extractErrorMessage(err, 'Unable to load patient details.'));
        }
      } finally {
        if (active) setDetailLoading(false);
      }
    };
    fetchPatientDetail();
    return () => {
      active = false;
    };
  }, [selectedPatientId]);

  const onRequestLink = async (values) => {
    setErrorMsg('');
    setSuccessMsg('');
    try {
      await caregiverService.linkPatient({
        patient_email: values.patient_email,
        relationship: values.relationship,
      });
      setSuccessMsg(
        'Caregiver request sent! The patient must approve your request before you can view their records.'
      );
      reset();
      await loadPatients();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not send caregiver link request.'));
    }
  };

  const handleConfirmUnlink = async () => {
    if (!unlinkTarget) return;
    try {
      await caregiverService.unlinkPatient(unlinkTarget.patient_id);
      setSuccessMsg(`Removed link for ${unlinkTarget.full_name}.`);
      setUnlinkTarget(null);
      await loadPatients();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not remove patient link.'));
    }
  };

  const selectedPatient = patients.find((p) => p.patient_id === selectedPatientId);

  return (
    <AppLayout>
      <div className="space-y-7">
        <div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-[#26344A]">
            Caregiver Monitoring Hub
          </h1>
          <p className="mt-1 text-lg text-[#50607A]">
            Welcome, {user?.full_name}. Monitor approved patients, missed-dose alerts, and weekly
            adherence trends.
          </p>
        </div>

        <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />
        <AlertBanner type="success" message={successMsg} onDismiss={() => setSuccessMsg('')} />

        {/* Link New Patient Form */}
        <Card className="bg-[#EEF5FF]/70">
          <h2 className="text-2xl font-extrabold flex items-center gap-2.5">
            <UserPlus className="h-6 w-6 text-[#355A9A]" aria-hidden="true" />
            <span>Request Access to a Patient</span>
          </h2>
          <p className="mt-1 text-base text-[#46566E]">
            Enter the patient&apos;s MediPal email address. They will receive a notification to
            approve your caregiver access.
          </p>
          <form onSubmit={handleSubmit(onRequestLink)} className="mt-5 grid gap-4 md:grid-cols-3">
            <div>
              <label htmlFor="patient_email" className="block text-base font-bold">
                Patient Email
              </label>
              <input
                id="patient_email"
                type="email"
                className="mt-1.5 w-full rounded-2xl border-2 border-[#D8D2F4] bg-white px-4 py-3 text-lg"
                placeholder="patient@example.com"
                {...register('patient_email', { required: 'Patient email is required.' })}
              />
              {errors.patient_email && (
                <p role="alert" className="mt-1 text-sm font-bold text-[#8B1E2B]">
                  {errors.patient_email.message}
                </p>
              )}
            </div>
            <div>
              <label htmlFor="relationship" className="block text-base font-bold">
                Relationship
              </label>
              <input
                id="relationship"
                type="text"
                className="mt-1.5 w-full rounded-2xl border-2 border-[#D8D2F4] bg-white px-4 py-3 text-lg"
                placeholder="e.g. Daughter, Son, Nurse"
                {...register('relationship', { required: 'Relationship is required.' })}
              />
              {errors.relationship && (
                <p role="alert" className="mt-1 text-sm font-bold text-[#8B1E2B]">
                  {errors.relationship.message}
                </p>
              )}
            </div>
            <div className="flex items-end">
              <Button type="submit" className="w-full" disabled={isSubmitting}>
                {isSubmitting ? 'Sending...' : 'Send Link Request'}
              </Button>
            </div>
          </form>
        </Card>

        {loading ? (
          <LoadingSpinner label="Loading assigned patients..." />
        ) : patients.length === 0 ? (
          <EmptyState
            icon={Users}
            title="No patients linked yet"
            description="Send a link request above using your loved one's registered email address."
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-3">
            {/* Patient Selector List */}
            <div className="space-y-4">
              <h2 className="text-2xl font-extrabold">Assigned Patients</h2>
              {patients.map((p) => {
                const isSelected = p.patient_id === selectedPatientId;
                const isAccepted = p.link_status === 'accepted';
                return (
                  <Card
                    key={p.patient_id}
                    className={`cursor-pointer transition-all ${
                      isSelected ? 'border-2 border-[#7A68D8] bg-[#F8F7FF]' : ''
                    }`}
                    onClick={() => isAccepted && setSelectedPatientId(p.patient_id)}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-xl font-extrabold text-[#26344A]">{p.full_name}</p>
                        <p className="text-base text-[#50607A]">{p.relationship}</p>
                        <p className="text-sm text-[#50607A]">{p.email}</p>
                      </div>
                      <StatusBadge status={p.link_status} />
                    </div>

                    {isAccepted && (
                      <div className="mt-4 grid grid-cols-3 gap-2 rounded-2xl bg-[#EEF5FF] p-3 text-center">
                        <div>
                          <p className="text-xs font-bold text-[#50607A]">Active</p>
                          <p className="text-lg font-extrabold">{p.active_medicines_count}</p>
                        </div>
                        <div>
                          <p className="text-xs font-bold text-[#50607A]">7d Rate</p>
                          <p className="text-lg font-extrabold">{p.weekly_adherence_percentage}%</p>
                        </div>
                        <div>
                          <p className="text-xs font-bold text-[#8B1E2B]">Missed Today</p>
                          <p className="text-lg font-extrabold">{p.missed_today_count}</p>
                        </div>
                      </div>
                    )}

                    <div className="mt-4 flex justify-end">
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={(e) => {
                          e.stopPropagation();
                          setUnlinkTarget(p);
                        }}
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                        <span>Remove</span>
                      </Button>
                    </div>
                  </Card>
                );
              })}
            </div>

            {/* Selected Patient Monitoring Panel */}
            <div className="lg:col-span-2 space-y-6">
              {!selectedPatient ? (
                <Card>
                  <p className="text-lg text-[#50607A]">
                    Select an accepted patient from the list to view their medicines, reminders,
                    and adherence reports.
                  </p>
                </Card>
              ) : detailLoading || !detail ? (
                <LoadingSpinner label={`Loading ${selectedPatient.full_name}'s details...`} />
              ) : (
                <>
                  <Card>
                    <div className="flex flex-wrap items-center justify-between gap-4">
                      <div>
                        <h2 className="text-2xl font-extrabold">{selectedPatient.full_name}</h2>
                        <p className="text-base text-[#50607A]">
                          {selectedPatient.email}
                          {selectedPatient.phone ? ` · ${selectedPatient.phone}` : ''}
                        </p>
                      </div>
                      <Link to={`/reports?patientId=${selectedPatient.patient_id}`}>
                        <Button variant="secondary" size="sm">
                          <BarChart3 className="h-4 w-4" aria-hidden="true" />
                          <span>Full Reports</span>
                        </Button>
                      </Link>
                    </div>

                    <div className="mt-5 grid gap-4 sm:grid-cols-3">
                      <div className="rounded-2xl bg-[#F8F7FF] p-4">
                        <p className="text-sm font-bold text-[#50607A]">30-Day Adherence</p>
                        <p className="mt-1 text-3xl font-extrabold">
                          {detail.summary.adherence_percentage}%
                        </p>
                      </div>
                      <div className="rounded-2xl bg-[#DCF5E7] p-4">
                        <p className="text-sm font-bold text-[#165B3A]">Doses Taken</p>
                        <p className="mt-1 text-3xl font-extrabold text-[#165B3A]">
                          {detail.summary.taken_count}
                        </p>
                      </div>
                      <div className="rounded-2xl bg-[#FDE2E4] p-4">
                        <p className="text-sm font-bold text-[#8B1E2B]">Doses Missed</p>
                        <p className="mt-1 text-3xl font-extrabold text-[#8B1E2B]">
                          {detail.summary.missed_count}
                        </p>
                      </div>
                    </div>
                  </Card>

                  {/* Weekly Trend Chart */}
                  <Card>
                    <h3 className="text-xl font-extrabold mb-4">Weekly Adherence Trend (%)</h3>
                    <div className="h-64 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={detail.weekly}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E5E1F8" />
                          <XAxis dataKey="label" tick={{ fill: '#26344A', fontSize: 13 }} />
                          <YAxis domain={[0, 100]} tick={{ fill: '#26344A', fontSize: 13 }} />
                          <Tooltip />
                          <Bar dataKey="adherence_percentage" name="Adherence %" fill="#A99BEA" radius={[10, 10, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>

                  <div className="grid gap-6 md:grid-cols-2">
                    <Card>
                      <h3 className="text-xl font-extrabold flex items-center gap-2">
                        <Pill className="h-5 w-5 text-[#5B4BB7]" aria-hidden="true" />
                        <span>Active Medicines</span>
                      </h3>
                      {detail.prescriptions.length === 0 ? (
                        <p className="mt-3 text-base text-[#50607A]">No active prescriptions.</p>
                      ) : (
                        <ul className="mt-4 space-y-3">
                          {detail.prescriptions.map((rx) => (
                            <li key={rx.id} className="rounded-2xl bg-[#F8F7FF] p-3.5">
                              <p className="font-extrabold">{rx.medicine_name}</p>
                              <p className="text-base text-[#50607A]">
                                {rx.dosage} · {rx.frequency} ({rx.scheduled_times.join(', ')})
                              </p>
                            </li>
                          ))}
                        </ul>
                      )}
                    </Card>

                    <Card>
                      <h3 className="text-xl font-extrabold flex items-center gap-2">
                        <CalendarClock className="h-5 w-5 text-[#355A9A]" aria-hidden="true" />
                        <span>Upcoming & Recent Activity</span>
                      </h3>
                      {detail.history.length === 0 && detail.upcoming.length === 0 ? (
                        <p className="mt-3 text-base text-[#50607A]">No activity recorded yet.</p>
                      ) : (
                        <ul className="mt-4 space-y-3">
                          {detail.history.slice(0, 5).map((item) => (
                            <li
                              key={item.id}
                              className="flex items-center justify-between rounded-2xl bg-[#F8F7FF] p-3.5"
                            >
                              <div>
                                <p className="font-bold">{item.medicine_name}</p>
                                <p className="text-sm text-[#50607A]">
                                  {formatFriendlyDateTime(item.action_time)}
                                </p>
                              </div>
                              <StatusBadge status={item.action} />
                            </li>
                          ))}
                        </ul>
                      )}
                    </Card>
                  </div>
                </>
              )}
            </div>
          </div>
        )}

        <ConfirmModal
          open={Boolean(unlinkTarget)}
          title="Remove Patient Link?"
          message={`Are you sure you want to remove your caregiver link with ${unlinkTarget?.full_name}?`}
          confirmLabel="Remove Link"
          onConfirm={handleConfirmUnlink}
          onCancel={() => setUnlinkTarget(null)}
        />
      </div>
    </AppLayout>
  );
}
