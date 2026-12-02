import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { BarChart3, Download } from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import LoadingSpinner from '../components/common/LoadingSpinner';
import AppLayout from '../components/layout/AppLayout';
import { useAuth } from '../context/AuthContext';
import { analyticsService } from '../services/analyticsService';
import { extractErrorMessage } from '../services/api';
import { caregiverService } from '../services/caregiverService';
import { downloadCsv } from '../utils/formatters';

const PIE_COLORS = ['#7EC8A4', '#F18E98', '#E0B3D6'];

export default function ReportsPage() {
  const { user } = useAuth();
  const isCaregiver = user?.role === 'caregiver';
  const [searchParams] = useSearchParams();

  const today = new Date().toISOString().slice(0, 10);
  const thirtyDaysAgo = new Date(Date.now() - 29 * 86400000).toISOString().slice(0, 10);

  const [patients, setPatients] = useState([]);
  const [selectedPatientId, setSelectedPatientId] = useState(searchParams.get('patientId') || '');
  const [startDate, setStartDate] = useState(thirtyDaysAgo);
  const [endDate, setEndDate] = useState(today);

  const [summary, setSummary] = useState(null);
  const [daily, setDaily] = useState([]);
  const [weekly, setWeekly] = useState([]);
  const [monthly, setMonthly] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    if (!isCaregiver) return;
    caregiverService.getPatients(false).then((list) => {
      setPatients(list);
      if (!selectedPatientId && list.length > 0) {
        setSelectedPatientId(list[0].patient_id);
      }
    }).catch(() => {});
  }, [isCaregiver, selectedPatientId]);

  const loadReports = useCallback(async () => {
    if (isCaregiver && !selectedPatientId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setErrorMsg('');
    try {
      const params = {
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        ...(isCaregiver ? { patient_id: selectedPatientId } : {}),
      };
      const [sumData, dailyData, weeklyData, monthlyData] = await Promise.all([
        analyticsService.getAdherenceSummary(params),
        analyticsService.getDaily(params),
        analyticsService.getWeekly(params),
        analyticsService.getMonthly(params),
      ]);
      setSummary(sumData);
      setDaily(dailyData);
      setWeekly(weeklyData);
      setMonthly(monthlyData);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to load adherence reports.'));
    } finally {
      setLoading(false);
    }
  }, [isCaregiver, selectedPatientId, startDate, endDate]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const handleExportCsv = () => {
    if (!daily.length && !summary?.medicine_breakdown?.length) return;
    const rows = daily.map((point) => ({
      Date: point.period_start,
      Label: point.label,
      Taken: point.taken,
      Missed: point.missed,
      Skipped: point.skipped,
      Pending: point.pending,
      AdherencePercentage: point.adherence_percentage,
    }));
    downloadCsv(`medipal-adherence-${startDate}-to-${endDate}.csv`, rows);
  };

  const pieData = summary
    ? [
        { name: 'Taken', value: summary.taken_count },
        { name: 'Missed', value: summary.missed_count },
        { name: 'Skipped', value: summary.skipped_count },
      ]
    : [];

  const timeOfDayData = summary
    ? Object.entries(summary.missed_by_time_of_day).map(([slot, count]) => ({
        slot: slot.charAt(0).toUpperCase() + slot.slice(1),
        missed: count,
      }))
    : [];

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl sm:text-4xl font-extrabold flex items-center gap-3">
              <BarChart3 className="h-9 w-9 text-[#5B4BB7]" aria-hidden="true" />
              <span>Reports & Analytics</span>
            </h1>
            <p className="mt-1 text-lg text-[#50607A]">
              Explore adherence trends, medicine-wise consistency, and export CSV reports.
            </p>
          </div>
          <Button variant="secondary" onClick={handleExportCsv} disabled={!daily.length}>
            <Download className="h-5 w-5" aria-hidden="true" />
            <span>Download CSV</span>
          </Button>
        </div>

        <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />

        {/* Filter Bar */}
        <Card className="p-5">
          <div className="grid gap-4 md:grid-cols-3">
            {isCaregiver && (
              <div>
                <label htmlFor="report-patient" className="block text-base font-bold">
                  Patient
                </label>
                <select
                  id="report-patient"
                  value={selectedPatientId}
                  onChange={(e) => setSelectedPatientId(e.target.value)}
                  className="mt-1.5 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-2.5 text-lg font-bold"
                >
                  {patients.map((p) => (
                    <option key={p.patient_id} value={p.patient_id}>
                      {p.full_name}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <div>
              <label htmlFor="report-start" className="block text-base font-bold">
                From Date
              </label>
              <input
                id="report-start"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="mt-1.5 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-2.5 text-lg"
              />
            </div>
            <div>
              <label htmlFor="report-end" className="block text-base font-bold">
                To Date
              </label>
              <input
                id="report-end"
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="mt-1.5 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-2.5 text-lg"
              />
            </div>
          </div>
        </Card>

        {loading ? (
          <LoadingSpinner label="Calculating adherence charts..." />
        ) : !summary ? (
          <Card>
            <p className="text-lg text-[#50607A]">
              No authorized patient records available to display yet.
            </p>
          </Card>
        ) : (
          <>
            {/* Top KPI Cards */}
            <div className="grid gap-4 sm:grid-cols-4">
              <Card className="bg-[#EEF5FF]">
                <p className="text-sm font-bold text-[#355A9A]">Overall Adherence</p>
                <p className="mt-2 text-4xl font-extrabold">{summary.adherence_percentage}%</p>
              </Card>
              <Card>
                <p className="text-sm font-bold text-[#165B3A]">Taken Doses</p>
                <p className="mt-2 text-4xl font-extrabold text-[#165B3A]">{summary.taken_count}</p>
              </Card>
              <Card>
                <p className="text-sm font-bold text-[#8B1E2B]">Missed Doses</p>
                <p className="mt-2 text-4xl font-extrabold text-[#8B1E2B]">{summary.missed_count}</p>
              </Card>
              <Card>
                <p className="text-sm font-bold text-[#6B2D5C]">Skipped Doses</p>
                <p className="mt-2 text-4xl font-extrabold text-[#6B2D5C]">{summary.skipped_count}</p>
              </Card>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              {/* Daily Adherence Chart */}
              <Card>
                <h2 className="text-xl font-extrabold mb-4">Daily Taken vs Missed Doses</h2>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={daily}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E1F8" />
                      <XAxis dataKey="label" tick={{ fill: '#26344A', fontSize: 12 }} />
                      <YAxis allowDecimals={false} tick={{ fill: '#26344A', fontSize: 12 }} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="taken" name="Taken" fill="#7EC8A4" radius={[6, 6, 0, 0]} />
                      <Bar dataKey="missed" name="Missed" fill="#F18E98" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              {/* Taken vs Missed Distribution */}
              <Card>
                <h2 className="text-xl font-extrabold mb-4">Dose Status Breakdown</h2>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={pieData}
                        dataKey="value"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        outerRadius={95}
                        label
                      >
                        {pieData.map((entry, idx) => (
                          <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              {/* Weekly & Monthly Trends */}
              <Card>
                <h2 className="text-xl font-extrabold mb-4">Weekly Adherence Trend (%)</h2>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={weekly}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E1F8" />
                      <XAxis dataKey="label" tick={{ fill: '#26344A', fontSize: 12 }} />
                      <YAxis domain={[0, 100]} tick={{ fill: '#26344A', fontSize: 12 }} />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="adherence_percentage"
                        name="Adherence %"
                        stroke="#7A68D8"
                        fill="#A99BEA"
                        fillOpacity={0.35}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card>
                <h2 className="text-xl font-extrabold mb-4">Monthly Adherence & Missed Times</h2>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={monthly.length > 0 ? monthly : timeOfDayData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E1F8" />
                      <XAxis
                        dataKey={monthly.length > 0 ? 'label' : 'slot'}
                        tick={{ fill: '#26344A', fontSize: 12 }}
                      />
                      <YAxis allowDecimals={false} tick={{ fill: '#26344A', fontSize: 12 }} />
                      <Tooltip />
                      <Bar
                        dataKey={monthly.length > 0 ? 'adherence_percentage' : 'missed'}
                        name={monthly.length > 0 ? 'Monthly Adherence %' : 'Missed Doses'}
                        fill="#A9C9F5"
                        radius={[8, 8, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>

            {/* Medicine-wise Adherence Table & Missed Time Stats */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <h2 className="text-xl font-extrabold mb-4">Medicine-Wise Adherence</h2>
                {summary.medicine_breakdown.length === 0 ? (
                  <p className="text-base text-[#50607A]">No medicine statistics yet.</p>
                ) : (
                  <div className="space-y-3">
                    {summary.medicine_breakdown.map((m) => (
                      <div
                        key={m.medicine_id}
                        className="rounded-2xl bg-[#F8F7FF] p-4 border border-[#E5E1F8]"
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-lg font-extrabold">
                            {m.medicine_name} ({m.dosage})
                          </span>
                          <span className="text-lg font-extrabold text-[#4B3CA7]">
                            {m.adherence_percentage}%
                          </span>
                        </div>
                        <p className="mt-1 text-base text-[#50607A]">
                          Taken: {m.taken} · Missed: {m.missed} · Skipped: {m.skipped}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </Card>

              <Card>
                <h2 className="text-xl font-extrabold mb-4">Missed Doses by Time of Day</h2>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={timeOfDayData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E1F8" />
                      <XAxis dataKey="slot" tick={{ fill: '#26344A', fontSize: 13 }} />
                      <YAxis allowDecimals={false} tick={{ fill: '#26344A', fontSize: 13 }} />
                      <Tooltip />
                      <Bar dataKey="missed" name="Missed Doses" fill="#F18E98" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>
          </>
        )}
      </div>
    </AppLayout>
  );
}
