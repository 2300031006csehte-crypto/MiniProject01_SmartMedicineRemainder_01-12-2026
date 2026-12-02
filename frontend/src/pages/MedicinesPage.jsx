import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Edit3, Pill, PlusCircle, Search, Trash2 } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import ConfirmModal from '../components/common/ConfirmModal';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';
import StatusBadge from '../components/common/StatusBadge';
import AppLayout from '../components/layout/AppLayout';
import { extractErrorMessage } from '../services/api';
import { medicineService } from '../services/medicineService';

export default function MedicinesPage() {
  const [medicines, setMedicines] = useState([]);
  const [prescriptions, setPrescriptions] = useState([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadData = useCallback(async () => {
    try {
      setErrorMsg('');
      const [meds, rxs] = await Promise.all([
        medicineService.listMedicines(),
        medicineService.listPrescriptions(),
      ]);
      setMedicines(meds);
      setPrescriptions(rxs);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to load medicines.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await medicineService.deleteMedicine(deleteTarget.id);
      setSuccessMsg(`${deleteTarget.name} and its schedule were deleted.`);
      setDeleteTarget(null);
      await loadData();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Failed to delete medicine.'));
    } finally {
      setDeleting(false);
    }
  };

  const rxByMedId = prescriptions.reduce((acc, rx) => {
    if (!acc[rx.medicine_id]) acc[rx.medicine_id] = [];
    acc[rx.medicine_id].push(rx);
    return acc;
  }, {});

  const filtered = medicines.filter((med) => {
    const matchesSearch = med.name.toLowerCase().includes(search.trim().toLowerCase());
    if (!matchesSearch) return false;
    if (statusFilter === 'all') return true;
    const medRxs = rxByMedId[med.id] || [];
    return medRxs.some((rx) => rx.status === statusFilter);
  });

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl sm:text-4xl font-extrabold">My Medicines</h1>
            <p className="mt-1 text-lg text-[#50607A]">
              Manage your prescriptions, dosages, and reminder times.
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
        <AlertBanner type="success" message={successMsg} onDismiss={() => setSuccessMsg('')} />

        {/* Search & Filter */}
        <Card className="p-5">
          <div className="flex flex-col md:flex-row gap-4 justify-between">
            <div className="relative flex-1">
              <Search
                className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-[#50607A]"
                aria-hidden="true"
              />
              <label htmlFor="med-search" className="sr-only">
                Search medicines
              </label>
              <input
                id="med-search"
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by medicine name..."
                className="w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] pl-12 pr-4 py-3 text-lg"
              />
            </div>

            <div className="flex flex-wrap gap-2" role="group" aria-label="Filter prescriptions">
              {[
                { key: 'all', label: 'All' },
                { key: 'active', label: 'Active' },
                { key: 'completed', label: 'Completed' },
              ].map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setStatusFilter(tab.key)}
                  className={`rounded-2xl px-5 py-3 text-base font-bold transition-colors ${
                    statusFilter === tab.key
                      ? 'bg-[#A99BEA] text-[#1D273B]'
                      : 'bg-[#EEF5FF] text-[#26344A] hover:bg-[#DCEAFF]'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>
        </Card>

        {loading ? (
          <LoadingSpinner label="Loading your medicines..." />
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={Pill}
            title="No medicines found"
            description="Add your first prescribed medicine and schedule so MediPal can remind you on time."
            action={
              <Link to="/medicines/add">
                <Button>Add Your First Medicine</Button>
              </Link>
            }
          />
        ) : (
          <div className="grid gap-5 md:grid-cols-2">
            {filtered.map((med) => {
              const medRxs = rxByMedId[med.id] || [];
              const primaryRx = medRxs[0];
              return (
                <Card key={med.id} className="flex flex-col justify-between gap-4">
                  <div>
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <span className="inline-block rounded-full bg-[#EEF5FF] px-3 py-1 text-sm font-bold capitalize text-[#355A9A]">
                          {med.type}
                        </span>
                        <h2 className="mt-2 text-2xl font-extrabold text-[#26344A]">{med.name}</h2>
                      </div>
                      {primaryRx && <StatusBadge status={primaryRx.status} />}
                    </div>

                    {med.instructions && (
                      <p className="mt-2 text-lg text-[#4B5B73]">{med.instructions}</p>
                    )}

                    {primaryRx && (
                      <div className="mt-4 rounded-2xl bg-[#F8F7FF] p-4 space-y-1.5 text-base">
                        <p>
                          <span className="font-bold">Dosage:</span> {primaryRx.dosage} ·{' '}
                          {primaryRx.frequency}
                        </p>
                        <p>
                          <span className="font-bold">Scheduled Times:</span>{' '}
                          {primaryRx.scheduled_times.join(', ')}
                        </p>
                        <p>
                          <span className="font-bold">Dates:</span> {primaryRx.start_date}
                          {primaryRx.end_date ? ` to ${primaryRx.end_date}` : ' (Ongoing)'}
                        </p>
                        {primaryRx.notes && (
                          <p className="text-[#50607A]">
                            <span className="font-bold">Notes:</span> {primaryRx.notes}
                          </p>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="flex flex-wrap gap-3 pt-2 border-t border-[#E5E1F8]">
                    <Link
                      to={`/medicines/edit/${med.id}${primaryRx ? `?rxId=${primaryRx.id}` : ''}`}
                      className="flex-1"
                    >
                      <Button variant="secondary" className="w-full" size="sm">
                        <Edit3 className="h-4 w-4" aria-hidden="true" />
                        <span>Edit</span>
                      </Button>
                    </Link>
                    <Button
                      variant="danger"
                      size="sm"
                      onClick={() => setDeleteTarget(med)}
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                      <span>Delete</span>
                    </Button>
                  </div>
                </Card>
              );
            })}
          </div>
        )}

        <ConfirmModal
          open={Boolean(deleteTarget)}
          title="Delete Medicine?"
          message={`Deleting "${deleteTarget?.name}" will also remove its prescriptions and upcoming reminders. This cannot be undone.`}
          confirmLabel="Delete Medicine"
          loading={deleting}
          onConfirm={handleDelete}
          onCancel={() => setDeleteTarget(null)}
        />
      </div>
    </AppLayout>
  );
}
