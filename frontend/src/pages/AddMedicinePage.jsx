import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Plus, Save, X } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import LoadingSpinner from '../components/common/LoadingSpinner';
import AppLayout from '../components/layout/AppLayout';
import { extractErrorMessage } from '../services/api';
import { medicineService } from '../services/medicineService';

const DAYS = [
  { value: 0, label: 'Mon' },
  { value: 1, label: 'Tue' },
  { value: 2, label: 'Wed' },
  { value: 3, label: 'Thu' },
  { value: 4, label: 'Fri' },
  { value: 5, label: 'Sat' },
  { value: 6, label: 'Sun' },
];

export default function AddMedicinePage() {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const rxId = searchParams.get('rxId');
  const isEditing = Boolean(id);
  const navigate = useNavigate();

  const [loading, setLoading] = useState(isEditing);
  const [errorMsg, setErrorMsg] = useState('');
  const [times, setTimes] = useState(['08:00']);
  const [newTime, setNewTime] = useState('20:00');
  const [selectedDays, setSelectedDays] = useState([0, 2, 4]);

  const todayStr = new Date().toISOString().slice(0, 10);

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({
    defaultValues: {
      name: '',
      type: 'tablet',
      dosage: '',
      instructions: '',
      frequency: 'Once daily',
      schedule_type: 'daily',
      start_date: todayStr,
      end_date: '',
      notes: '',
      status: 'active',
    },
  });

  const scheduleType = watch('schedule_type');

  useEffect(() => {
    if (!isEditing) return;
    const loadExisting = async () => {
      try {
        const med = await medicineService.getMedicine(id);
        let rx = null;
        if (rxId) {
          rx = await medicineService.getPrescription(rxId);
        } else {
          const allRx = await medicineService.listPrescriptions();
          rx = allRx.find((r) => r.medicine_id === id) || null;
        }

        reset({
          name: med.name,
          type: med.type,
          instructions: med.instructions || '',
          dosage: rx?.dosage || '',
          frequency: rx?.frequency || 'Once daily',
          schedule_type: rx?.schedule_type || 'daily',
          start_date: rx?.start_date || todayStr,
          end_date: rx?.end_date || '',
          notes: rx?.notes || '',
          status: rx?.status || 'active',
        });
        if (rx?.scheduled_times?.length) {
          setTimes(rx.scheduled_times);
        }
        if (rx?.days_of_week?.length) {
          setSelectedDays(rx.days_of_week);
        }
      } catch (err) {
        setErrorMsg(extractErrorMessage(err, 'Could not load medicine details.'));
      } finally {
        setLoading(false);
      }
    };
    loadExisting();
  }, [id, rxId, isEditing, reset, todayStr]);

  const addTimeSlot = () => {
    if (!newTime) return;
    if (!times.includes(newTime)) {
      setTimes([...times, newTime].sort());
    }
  };

  const removeTimeSlot = (t) => {
    if (times.length <= 1) return;
    setTimes(times.filter((item) => item !== t));
  };

  const toggleDay = (dayVal) => {
    setSelectedDays((prev) =>
      prev.includes(dayVal) ? prev.filter((d) => d !== dayVal) : [...prev, dayVal].sort()
    );
  };

  const onSubmit = async (values) => {
    setErrorMsg('');
    if (times.length === 0) {
      setErrorMsg('Please add at least one scheduled time.');
      return;
    }
    if (values.schedule_type !== 'daily' && selectedDays.length === 0) {
      setErrorMsg('Please choose at least one day of the week.');
      return;
    }

    try {
      let medicineId = id;
      if (isEditing) {
        await medicineService.updateMedicine(id, {
          name: values.name,
          type: values.type,
          instructions: values.instructions,
        });
      } else {
        const createdMed = await medicineService.createMedicine({
          name: values.name,
          type: values.type,
          instructions: values.instructions,
        });
        medicineId = createdMed.id;
      }

      const rxPayload = {
        medicine_id: medicineId,
        dosage: values.dosage,
        frequency: values.frequency,
        schedule_type: values.schedule_type,
        scheduled_times: times,
        days_of_week: values.schedule_type === 'daily' ? [] : selectedDays,
        start_date: values.start_date,
        end_date: values.end_date || null,
        notes: values.notes,
        status: values.status,
      };

      if (isEditing && rxId) {
        await medicineService.updatePrescription(rxId, rxPayload);
      } else {
        await medicineService.createPrescription(rxPayload);
      }

      navigate('/medicines');
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to save medicine. Please review the form.'));
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6 max-w-3xl">
        <div className="flex items-center gap-3">
          <Link to="/medicines">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              <span>Back</span>
            </Button>
          </Link>
          <h1 className="text-3xl font-extrabold">
            {isEditing ? 'Edit Medicine & Schedule' : 'Add New Medicine'}
          </h1>
        </div>

        <AlertBanner
          type="info"
          message="Enter dosage and instructions exactly as prescribed by your healthcare provider. MediPal AI never alters your prescription."
        />
        <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />

        {loading ? (
          <LoadingSpinner label="Loading medicine details..." />
        ) : (
          <Card className="p-7">
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-6" noValidate>
              <div className="grid gap-5 sm:grid-cols-2">
                <div>
                  <label htmlFor="name" className="block text-lg font-bold">
                    Medicine Name
                  </label>
                  <input
                    id="name"
                    type="text"
                    className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                    placeholder="e.g. Metformin"
                    {...register('name', { required: 'Medicine name is required.' })}
                  />
                  {errors.name && (
                    <p role="alert" className="mt-1 text-base font-bold text-[#8B1E2B]">
                      {errors.name.message}
                    </p>
                  )}
                </div>

                <div>
                  <label htmlFor="type" className="block text-lg font-bold">
                    Medicine Type
                  </label>
                  <select
                    id="type"
                    className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                    {...register('type')}
                  >
                    <option value="tablet">Tablet</option>
                    <option value="capsule">Capsule</option>
                    <option value="syrup">Syrup</option>
                    <option value="injection">Injection</option>
                    <option value="other">Other</option>
                  </select>
                </div>
              </div>

              <div className="grid gap-5 sm:grid-cols-2">
                <div>
                  <label htmlFor="dosage" className="block text-lg font-bold">
                    Prescribed Dosage
                  </label>
                  <input
                    id="dosage"
                    type="text"
                    className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                    placeholder="e.g. 500 mg or 1 tablet"
                    {...register('dosage', { required: 'Dosage is required.' })}
                  />
                  {errors.dosage && (
                    <p role="alert" className="mt-1 text-base font-bold text-[#8B1E2B]">
                      {errors.dosage.message}
                    </p>
                  )}
                </div>

                <div>
                  <label htmlFor="frequency" className="block text-lg font-bold">
                    Frequency
                  </label>
                  <input
                    id="frequency"
                    type="text"
                    className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                    placeholder="e.g. Twice daily"
                    {...register('frequency', { required: 'Frequency is required.' })}
                  />
                  {errors.frequency && (
                    <p role="alert" className="mt-1 text-base font-bold text-[#8B1E2B]">
                      {errors.frequency.message}
                    </p>
                  )}
                </div>
              </div>

              <div>
                <label htmlFor="instructions" className="block text-lg font-bold">
                  Prescribed Instructions
                </label>
                <textarea
                  id="instructions"
                  rows={2}
                  className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                  placeholder="e.g. Take with food and a glass of water"
                  {...register('instructions')}
                />
              </div>

              <div className="grid gap-5 sm:grid-cols-3">
                <div>
                  <label htmlFor="schedule_type" className="block text-lg font-bold">
                    Schedule Type
                  </label>
                  <select
                    id="schedule_type"
                    className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                    {...register('schedule_type')}
                  >
                    <option value="daily">Daily</option>
                    <option value="weekly">Weekly</option>
                    <option value="custom">Custom Days</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="start_date" className="block text-lg font-bold">
                    Start Date
                  </label>
                  <input
                    id="start_date"
                    type="date"
                    className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                    {...register('start_date', { required: 'Start date is required.' })}
                  />
                </div>

                <div>
                  <label htmlFor="end_date" className="block text-lg font-bold">
                    End Date (Optional)
                  </label>
                  <input
                    id="end_date"
                    type="date"
                    className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                    {...register('end_date')}
                  />
                </div>
              </div>

              {scheduleType !== 'daily' && (
                <div>
                  <span className="block text-lg font-bold">Days of Week</span>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {DAYS.map((day) => {
                      const active = selectedDays.includes(day.value);
                      return (
                        <button
                          key={day.value}
                          type="button"
                          onClick={() => toggleDay(day.value)}
                          className={`rounded-2xl px-4 py-2.5 text-base font-bold border-2 ${
                            active
                              ? 'bg-[#A99BEA] border-[#7A68D8] text-[#1D273B]'
                              : 'bg-white border-[#D8D2F4] text-[#4B5B73]'
                          }`}
                        >
                          {day.label}
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Scheduled Times */}
              <div>
                <span className="block text-lg font-bold">Reminder Times</span>
                <div className="mt-2 flex flex-wrap gap-2.5">
                  {times.map((t) => (
                    <span
                      key={t}
                      className="inline-flex items-center gap-2 rounded-2xl bg-[#EEF5FF] border border-[#A9C9F5] px-4 py-2 text-lg font-bold"
                    >
                      {t}
                      {times.length > 1 && (
                        <button
                          type="button"
                          onClick={() => removeTimeSlot(t)}
                          aria-label={`Remove time ${t}`}
                          className="rounded-full p-0.5 hover:bg-[#DCEAFF]"
                        >
                          <X className="h-4 w-4" />
                        </button>
                      )}
                    </span>
                  ))}
                </div>
                <div className="mt-3 flex flex-wrap items-center gap-3">
                  <label htmlFor="new_time" className="sr-only">
                    Add reminder time
                  </label>
                  <input
                    id="new_time"
                    type="time"
                    value={newTime}
                    onChange={(e) => setNewTime(e.target.value)}
                    className="rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-2.5 text-lg"
                  />
                  <Button type="button" variant="secondary" size="sm" onClick={addTimeSlot}>
                    <Plus className="h-4 w-4" aria-hidden="true" />
                    <span>Add Time</span>
                  </Button>
                </div>
              </div>

              <div className="grid gap-5 sm:grid-cols-2">
                <div>
                  <label htmlFor="status" className="block text-lg font-bold">
                    Prescription Status
                  </label>
                  <select
                    id="status"
                    className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                    {...register('status')}
                  >
                    <option value="active">Active</option>
                    <option value="completed">Completed</option>
                    <option value="paused">Paused</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="notes" className="block text-lg font-bold">
                    Optional Notes
                  </label>
                  <input
                    id="notes"
                    type="text"
                    className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                    placeholder="e.g. Refill on 15th"
                    {...register('notes')}
                  />
                </div>
              </div>

              <div className="flex flex-wrap gap-3 pt-2">
                <Button type="submit" size="lg" disabled={isSubmitting}>
                  <Save className="h-5 w-5" aria-hidden="true" />
                  <span>{isSubmitting ? 'Saving...' : 'Save Medicine & Schedule'}</span>
                </Button>
                <Link to="/medicines">
                  <Button type="button" variant="outline" size="lg">
                    Cancel
                  </Button>
                </Link>
              </div>
            </form>
          </Card>
        )}
      </div>
    </AppLayout>
  );
}
