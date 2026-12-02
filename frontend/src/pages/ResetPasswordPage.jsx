import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { HeartPulse, KeyRound } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import { extractErrorMessage } from '../services/api';
import { authService } from '../services/authService';

export default function ResetPasswordPage() {
  const navigate = useNavigate();
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm();

  const passwordVal = watch('password');

  const onSubmit = async ({ password }) => {
    setErrorMsg('');
    setSuccessMsg('');
    try {
      const res = await authService.updatePasswordWithRecovery(password);
      setSuccessMsg(res.message);
      setTimeout(() => navigate('/login'), 1800);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to update password. Please request a fresh reset link.'));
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

      <Card className="w-full max-w-md p-6 sm:p-8">
        <h1 className="text-3xl font-extrabold text-[#26344A]">Choose a New Password</h1>
        <p className="mt-2 text-lg text-[#50607A]">
          Enter your new password below to finish resetting your account.
        </p>

        <div className="mt-5 space-y-3">
          <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />
          <AlertBanner type="success" message={successMsg} />
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-5" noValidate>
          <div>
            <label htmlFor="password" className="block text-lg font-bold text-[#26344A]">
              New Password
            </label>
            <input
              id="password"
              type="password"
              className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg"
              placeholder="At least 8 characters"
              {...register('password', {
                required: 'Please enter a new password.',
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
              Confirm New Password
            </label>
            <input
              id="confirmPassword"
              type="password"
              className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg"
              placeholder="Re-enter new password"
              {...register('confirmPassword', {
                required: 'Please confirm your password.',
                validate: (val) => val === passwordVal || 'Passwords do not match.',
              })}
            />
            {errors.confirmPassword && (
              <p role="alert" className="mt-1.5 text-base font-bold text-[#8B1E2B]">
                {errors.confirmPassword.message}
              </p>
            )}
          </div>

          <Button type="submit" className="w-full" size="lg" disabled={isSubmitting}>
            <KeyRound className="h-5 w-5" aria-hidden="true" />
            <span>{isSubmitting ? 'Updating Password...' : 'Save New Password'}</span>
          </Button>
        </form>
      </Card>
      </div>
    </div>
  );
}
