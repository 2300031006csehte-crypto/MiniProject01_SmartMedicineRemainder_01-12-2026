import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { HeartPulse, UserPlus } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage } from '../services/api';
import { authService } from '../services/authService';

export default function RegisterPage() {
  const [searchParams] = useSearchParams();
  const initialRole = searchParams.get('role') === 'caregiver' ? 'caregiver' : 'patient';
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();

  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [pendingEmail, setPendingEmail] = useState('');
  const [resending, setResending] = useState(false);

  const detectedTimezone =
    Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm({
    defaultValues: {
      role: initialRole,
      timezone: detectedTimezone,
    },
  });

  const selectedRole = watch('role');
  const passwordValue = watch('password');

  const onSubmit = async (values) => {
    setErrorMsg('');
    setSuccessMsg('');
    try {
      const payload = {
        full_name: values.full_name,
        email: values.email,
        phone: values.phone || null,
        password: values.password,
        role: values.role,
        timezone: values.timezone || detectedTimezone,
      };
      const result = await registerUser(payload);
      if (result.requires_email_confirmation || !result.access_token) {
        setPendingEmail(values.email);
        setSuccessMsg(result.message);
      } else {
        navigate(values.role === 'caregiver' ? '/caregiver' : '/dashboard');
      }
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not create your account. Please check your details.'));
    }
  };

  const handleResendVerification = async () => {
    if (!pendingEmail) return;
    setResending(true);
    setErrorMsg('');
    try {
      const res = await authService.resendVerification(pendingEmail);
      setSuccessMsg(res.message);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to resend verification email right now.'));
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="min-h-dvh w-full overflow-x-hidden overflow-y-auto bg-[#F8F7FF] px-4 py-8 sm:py-10 flex flex-col items-center">
      <div className="my-auto flex w-full flex-col items-center">
      <Link to="/" className="mb-6 flex items-center gap-3">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#A99BEA] text-[#1D273B]">
          <HeartPulse className="h-7 w-7" aria-hidden="true" />
        </div>
        <span className="text-3xl font-extrabold text-[#26344A]">MediPal</span>
      </Link>

      <Card className="w-full max-w-xl p-6 sm:p-8">
        <h1 className="text-3xl font-extrabold text-[#26344A]">Create Your MediPal Account</h1>
        <p className="mt-2 text-lg text-[#50607A]">
          Choose whether you are managing your own medicines or caring for a loved one.
        </p>

        {/* Role Selector Tabs */}
        <div className="mt-6 grid grid-cols-2 gap-3" role="group" aria-label="Account role">
          <button
            type="button"
            onClick={() => setValue('role', 'patient')}
            className={`rounded-2xl border-2 px-4 py-3.5 text-lg font-extrabold transition-colors ${
              selectedRole === 'patient'
                ? 'border-[#7A68D8] bg-[#EEF5FF] text-[#26344A]'
                : 'border-[#E5E1F8] bg-white text-[#50607A]'
            }`}
          >
            Patient Account
          </button>
          <button
            type="button"
            onClick={() => setValue('role', 'caregiver')}
            className={`rounded-2xl border-2 px-4 py-3.5 text-lg font-extrabold transition-colors ${
              selectedRole === 'caregiver'
                ? 'border-[#7A68D8] bg-[#F5DDF0] text-[#26344A]'
                : 'border-[#E5E1F8] bg-white text-[#50607A]'
            }`}
          >
            Caregiver Account
          </button>
        </div>

        <div className="mt-5 space-y-3">
          <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />
          <AlertBanner type="success" message={successMsg} />
          {pendingEmail && (
            <div className="flex items-center justify-between gap-3 rounded-2xl bg-[#EEF5FF] px-4 py-3 border border-[#A9C9F5]">
              <span className="text-base font-semibold text-[#26344A]">
                Didn&apos;t receive the verification email?
              </span>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                disabled={resending}
                onClick={handleResendVerification}
              >
                {resending ? 'Sending...' : 'Resend Email'}
              </Button>
            </div>
          )}
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-5" noValidate>
          <input type="hidden" {...register('role')} />
          <input type="hidden" {...register('timezone')} />

          <div>
            <label htmlFor="full_name" className="block text-lg font-bold text-[#26344A]">
              Full Name
            </label>
            <input
              id="full_name"
              type="text"
              autoComplete="name"
              className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg"
              placeholder="e.g. Eleanor Vance"
              {...register('full_name', {
                required: 'Please enter your full name.',
                minLength: { value: 2, message: 'Name must be at least 2 characters.' },
              })}
            />
            {errors.full_name && (
              <p role="alert" className="mt-1.5 text-base font-bold text-[#8B1E2B]">
                {errors.full_name.message}
              </p>
            )}
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label htmlFor="email" className="block text-lg font-bold text-[#26344A]">
                Email Address
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg"
                placeholder="you@example.com"
                {...register('email', { required: 'Please enter your email address.' })}
              />
              {errors.email && (
                <p role="alert" className="mt-1.5 text-base font-bold text-[#8B1E2B]">
                  {errors.email.message}
                </p>
              )}
            </div>

            <div>
              <label htmlFor="phone" className="block text-lg font-bold text-[#26344A]">
                Phone Number
              </label>
              <input
                id="phone"
                type="tel"
                autoComplete="tel"
                className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg"
                placeholder="(555) 123-4567"
                {...register('phone')}
              />
            </div>
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label htmlFor="password" className="block text-lg font-bold text-[#26344A]">
                Password
              </label>
              <input
                id="password"
                type="password"
                autoComplete="new-password"
                className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg"
                placeholder="At least 8 characters"
                {...register('password', {
                  required: 'Please create a password.',
                  minLength: { value: 8, message: 'Password must be at least 8 characters.' },
                })}
              />
              {errors.password && (
                <p role="alert" className="mt-1.5 text-base font-bold text-[#8B1E2B]">
                  {errors.password.message}
                </p>
              )}
            </div>

            <div>
              <label htmlFor="confirmPassword" className="block text-lg font-bold text-[#26344A]">
                Confirm Password
              </label>
              <input
                id="confirmPassword"
                type="password"
                autoComplete="new-password"
                className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg"
                placeholder="Re-enter password"
                {...register('confirmPassword', {
                  required: 'Please confirm your password.',
                  validate: (value) => value === passwordValue || 'Passwords do not match.',
                })}
              />
              {errors.confirmPassword && (
                <p role="alert" className="mt-1.5 text-base font-bold text-[#8B1E2B]">
                  {errors.confirmPassword.message}
                </p>
              )}
            </div>
          </div>

          <Button type="submit" className="w-full" size="lg" disabled={isSubmitting}>
            <UserPlus className="h-5 w-5" aria-hidden="true" />
            <span>
              {isSubmitting
                ? 'Creating Account...'
                : `Create ${selectedRole === 'caregiver' ? 'Caregiver' : 'Patient'} Account`}
            </span>
          </Button>
        </form>

        <p className="mt-6 text-center text-lg text-[#50607A]">
          Already have an account?{' '}
          <Link to="/login" className="font-extrabold text-[#4B3CA7] hover:underline">
            Sign in
          </Link>
        </p>
      </Card>
      </div>
    </div>
  );
}
