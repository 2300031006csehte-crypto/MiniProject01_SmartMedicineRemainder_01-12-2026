import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { HeartPulse, KeyRound, LogIn, Mail } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage } from '../services/api';
import { authService } from '../services/authService';

export default function LoginPage() {
  const { login, verifyOtpLogin } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState('password'); // 'password' | 'otp'
  const [otpSent, setOtpSent] = useState(false);
  const [otpEmail, setOtpEmail] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [otpBusy, setOtpBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [infoMsg, setInfoMsg] = useState('');

  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm();

  const onSubmit = async (values) => {
    setErrorMsg('');
    setInfoMsg('');
    try {
      const result = await login(values);
      const role = result?.user?.role;
      navigate(role === 'caregiver' ? '/caregiver' : '/dashboard');
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to sign in. Please check your email and password.'));
    }
  };

  const handleSendOtp = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setInfoMsg('');
    if (!otpEmail.trim()) {
      setErrorMsg('Please enter your email address.');
      return;
    }
    setOtpBusy(true);
    try {
      const res = await authService.sendOtp(otpEmail.trim());
      setOtpSent(true);
      setInfoMsg(res.message);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not send OTP email.'));
    } finally {
      setOtpBusy(false);
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setInfoMsg('');
    if (!otpCode.trim()) {
      setErrorMsg('Please enter the 6-digit verification code from your email.');
      return;
    }
    setOtpBusy(true);
    try {
      const result = await verifyOtpLogin({
        email: otpEmail.trim(),
        token: otpCode.trim(),
        otp_type: 'email',
      });
      const role = result?.user?.role;
      navigate(role === 'caregiver' ? '/caregiver' : '/dashboard');
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Invalid or expired OTP code.'));
    } finally {
      setOtpBusy(false);
    }
  };

  const handleResendSignupEmail = async () => {
    const emailVal = (getValues('email') || otpEmail || '').trim();
    if (!emailVal) {
      setErrorMsg('Enter your email address first to resend your verification email.');
      return;
    }
    setErrorMsg('');
    setInfoMsg('');
    try {
      const res = await authService.resendVerification(emailVal);
      setInfoMsg(res.message);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not resend verification email.'));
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
        <h1 className="text-3xl font-extrabold text-[#26344A]">Welcome Back</h1>
        <p className="mt-2 text-lg text-[#50607A]">
          Sign in to check your medicine schedule and reminders.
        </p>

        {/* Sign-in Mode Tabs */}
        <div className="mt-5 grid grid-cols-2 gap-2.5">
          <button
            type="button"
            onClick={() => {
              setMode('password');
              setErrorMsg('');
            }}
            className={`rounded-2xl border-2 px-3 py-2.5 text-base font-extrabold ${
              mode === 'password'
                ? 'border-[#7A68D8] bg-[#EEF5FF] text-[#26344A]'
                : 'border-[#E5E1F8] bg-white text-[#50607A]'
            }`}
          >
            Password
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('otp');
              setErrorMsg('');
            }}
            className={`rounded-2xl border-2 px-3 py-2.5 text-base font-extrabold ${
              mode === 'otp'
                ? 'border-[#7A68D8] bg-[#F5DDF0] text-[#26344A]'
                : 'border-[#E5E1F8] bg-white text-[#50607A]'
            }`}
          >
            Email OTP
          </button>
        </div>

        <div className="mt-5 space-y-3">
          <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />
          <AlertBanner type="success" message={infoMsg} onDismiss={() => setInfoMsg('')} />
        </div>

        {mode === 'password' ? (
          <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-5" noValidate>
            <div>
              <label htmlFor="email" className="block text-lg font-bold text-[#26344A]">
                Email Address
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg text-[#26344A]"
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
              <div className="flex items-center justify-between">
                <label htmlFor="password" className="block text-lg font-bold text-[#26344A]">
                  Password
                </label>
                <Link
                  to="/forgot-password"
                  className="text-base font-bold text-[#4B3CA7] hover:underline"
                >
                  Forgot password?
                </Link>
              </div>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg text-[#26344A]"
                placeholder="Enter your password"
                {...register('password', { required: 'Please enter your password.' })}
              />
              {errors.password && (
                <p role="alert" className="mt-1.5 text-base font-bold text-[#8B1E2B]">
                  {errors.password.message}
                </p>
              )}
            </div>

            <Button type="submit" className="w-full" size="lg" disabled={isSubmitting}>
              <LogIn className="h-5 w-5" aria-hidden="true" />
              <span>{isSubmitting ? 'Signing In...' : 'Sign In'}</span>
            </Button>

            <div className="text-center">
              <button
                type="button"
                onClick={handleResendSignupEmail}
                className="text-base font-bold text-[#4B3CA7] hover:underline"
              >
                Need a new verification email? Resend
              </button>
            </div>
          </form>
        ) : (
          <form
            onSubmit={otpSent ? handleVerifyOtp : handleSendOtp}
            className="mt-6 space-y-5"
            noValidate
          >
            <div>
              <label htmlFor="otp-email" className="block text-lg font-bold text-[#26344A]">
                Email Address
              </label>
              <input
                id="otp-email"
                type="email"
                value={otpEmail}
                onChange={(e) => setOtpEmail(e.target.value)}
                className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg text-[#26344A]"
                placeholder="you@example.com"
              />
            </div>

            {otpSent && (
              <div>
                <label htmlFor="otp-code" className="block text-lg font-bold text-[#26344A]">
                  One-Time Code (6 digits)
                </label>
                <input
                  id="otp-code"
                  type="text"
                  inputMode="numeric"
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value)}
                  className="mt-2 w-full rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3.5 text-lg tracking-widest text-[#26344A]"
                  placeholder="123456"
                />
              </div>
            )}

            <Button type="submit" className="w-full" size="lg" disabled={otpBusy}>
              {otpSent ? <KeyRound className="h-5 w-5" /> : <Mail className="h-5 w-5" />}
              <span>
                {otpBusy
                  ? 'Please wait...'
                  : otpSent
                  ? 'Verify OTP & Sign In'
                  : 'Send Email OTP'}
              </span>
            </Button>

            {otpSent && (
              <div className="text-center">
                <button
                  type="button"
                  onClick={handleSendOtp}
                  className="text-base font-bold text-[#4B3CA7] hover:underline"
                >
                  Resend OTP Code
                </button>
              </div>
            )}
          </form>
        )}

        <p className="mt-6 text-center text-lg text-[#50607A]">
          New to MediPal?{' '}
          <Link to="/register" className="font-extrabold text-[#4B3CA7] hover:underline">
            Create an account
          </Link>
        </p>
      </Card>
      </div>
    </div>
  );
}
