import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link } from 'react-router-dom';
import { HeartPulse, Mail } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import { extractErrorMessage } from '../services/api';
import { authService } from '../services/authService';

export default function ForgotPasswordPage() {
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm();

  const onSubmit = async ({ email }) => {
    setErrorMsg('');
    setSuccessMsg('');
    try {
      const res = await authService.forgotPassword(email);
      setSuccessMsg(res.message);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to send reset link.'));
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
        <h1 className="text-3xl font-extrabold text-[#26344A]">Reset Your Password</h1>
        <p className="mt-2 text-lg text-[#50607A]">
          Enter your email address and we will send you a password reset link.
        </p>

        <div className="mt-5 space-y-3">
          <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />
          <AlertBanner type="success" message={successMsg} />
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-5" noValidate>
          <div>
            <label htmlFor="email" className="block text-lg font-bold text-[#26344A]">
              Email Address
            </label>
            <input
              id="email"
              type="email"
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

          <Button type="submit" className="w-full" size="lg" disabled={isSubmitting}>
            <Mail className="h-5 w-5" aria-hidden="true" />
            <span>{isSubmitting ? 'Sending Link...' : 'Send Reset Link'}</span>
          </Button>
        </form>

        <p className="mt-6 text-center text-lg">
          <Link to="/login" className="font-extrabold text-[#4B3CA7] hover:underline">
            Back to Sign In
          </Link>
        </p>
      </Card>
      </div>
    </div>
  );
}
