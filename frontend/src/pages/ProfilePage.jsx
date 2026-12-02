import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Save, ShieldCheck, UserCircle } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import StatusBadge from '../components/common/StatusBadge';
import AppLayout from '../components/layout/AppLayout';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage } from '../services/api';
import { authService } from '../services/authService';
import { caregiverService } from '../services/caregiverService';

export default function ProfilePage() {
  const { user, refreshProfile } = useAuth();
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [caregiverLinks, setCaregiverLinks] = useState([]);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm();

  useEffect(() => {
    if (user) {
      reset({
        full_name: user.full_name || '',
        phone: user.phone || '',
        timezone: user.timezone || 'UTC',
        date_of_birth: user.date_of_birth || '',
      });
    }
  }, [user, reset]);

  const loadLinks = useCallback(async () => {
    if (user?.role !== 'patient') return;
    try {
      const links = await caregiverService.getPatientCaregiverLinks();
      setCaregiverLinks(links);
    } catch {
      // ignore
    }
  }, [user?.role]);

  useEffect(() => {
    loadLinks();
  }, [loadLinks]);

  const onSubmit = async (values) => {
    setErrorMsg('');
    setSuccessMsg('');
    try {
      await authService.updateMe({
        full_name: values.full_name,
        phone: values.phone || null,
        timezone: values.timezone || 'UTC',
        date_of_birth: values.date_of_birth || null,
      });
      await refreshProfile();
      setSuccessMsg('Your profile has been updated.');
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to update profile.'));
    }
  };

  const handleLinkStatus = async (linkId, status) => {
    try {
      await caregiverService.respondToCaregiverLink(linkId, status);
      setSuccessMsg(`Caregiver access ${status}.`);
      await loadLinks();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to update caregiver link.'));
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6 max-w-3xl">
        <div>
          <h1 className="text-3xl sm:text-4xl font-extrabold flex items-center gap-3">
            <UserCircle className="h-9 w-9 text-[#5B4BB7]" aria-hidden="true" />
            <span>Profile & Preferences</span>
          </h1>
          <p className="mt-1 text-lg text-[#50607A]">
            Manage your contact information, local timezone, and caregiver permissions.
          </p>
        </div>

        <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />
        <AlertBanner type="success" message={successMsg} onDismiss={() => setSuccessMsg('')} />

        <Card className="p-7">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-[#EEF5FF] p-4">
            <div>
              <p className="text-sm font-bold text-[#355A9A]">Account Email</p>
              <p className="text-lg font-extrabold">{user?.email}</p>
            </div>
            <span className="rounded-full bg-white px-4 py-1.5 text-base font-extrabold capitalize border border-[#A9C9F5]">
              {user?.role} Account
            </span>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
            <div>
              <label htmlFor="full_name" className="block text-lg font-bold">
                Full Name
              </label>
              <input
                id="full_name"
                type="text"
                className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                {...register('full_name', { required: 'Full name is required.' })}
              />
              {errors.full_name && (
                <p role="alert" className="mt-1 text-base font-bold text-[#8B1E2B]">
                  {errors.full_name.message}
                </p>
              )}
            </div>

            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <label htmlFor="phone" className="block text-lg font-bold">
                  Phone Number
                </label>
                <input
                  id="phone"
                  type="tel"
                  className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                  {...register('phone')}
                />
              </div>

              <div>
                <label htmlFor="timezone" className="block text-lg font-bold">
                  Local Timezone
                </label>
                <input
                  id="timezone"
                  type="text"
                  className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                  placeholder="e.g. America/New_York or Asia/Kolkata"
                  {...register('timezone')}
                />
              </div>
            </div>

            {user?.role === 'patient' && (
              <div>
                <label htmlFor="date_of_birth" className="block text-lg font-bold">
                  Date of Birth (Optional)
                </label>
                <input
                  id="date_of_birth"
                  type="date"
                  className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
                  {...register('date_of_birth')}
                />
              </div>
            )}

            <Button type="submit" size="lg" disabled={isSubmitting}>
              <Save className="h-5 w-5" aria-hidden="true" />
              <span>{isSubmitting ? 'Saving...' : 'Save Changes'}</span>
            </Button>
          </form>
        </Card>

        {user?.role === 'patient' && (
          <Card className="p-7">
            <h2 className="text-2xl font-extrabold flex items-center gap-2.5">
              <ShieldCheck className="h-6 w-6 text-[#5B4BB7]" aria-hidden="true" />
              <span>Authorized Caregivers</span>
            </h2>
            <p className="mt-1 text-base text-[#50607A]">
              Only caregivers you explicitly approve can view your medicines and adherence alerts.
            </p>

            {caregiverLinks.length === 0 ? (
              <p className="mt-4 text-lg text-[#50607A]">
                No caregiver link requests yet.
              </p>
            ) : (
              <div className="mt-5 space-y-3">
                {caregiverLinks.map((link) => (
                  <div
                    key={link.id}
                    className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 rounded-2xl bg-[#F8F7FF] p-4 border border-[#E5E1F8]"
                  >
                    <div>
                      <p className="text-lg font-extrabold">{link.caregiver_name}</p>
                      <p className="text-base text-[#50607A]">
                        {link.caregiver_email} · {link.relationship}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2.5">
                      <StatusBadge status={link.status} />
                      {link.status !== 'accepted' && (
                        <Button
                          size="sm"
                          variant="success"
                          onClick={() => handleLinkStatus(link.id, 'accepted')}
                        >
                          Approve
                        </Button>
                      )}
                      {link.status !== 'revoked' && (
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => handleLinkStatus(link.id, 'revoked')}
                        >
                          Revoke
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        )}
      </div>
    </AppLayout>
  );
}
