import { AlertCircle, CheckCircle2, Info } from 'lucide-react';

export default function AlertBanner({ type = 'info', message, onDismiss }) {
  if (!message) return null;

  const styles = {
    error: 'bg-[#FDE2E4] border-[#F4B4BB] text-[#7D1D29]',
    success: 'bg-[#DCF5E7] border-[#9AD8B6] text-[#165B3A]',
    info: 'bg-[#EEF5FF] border-[#A9C9F5] text-[#26344A]',
  };

  const Icon = type === 'error' ? AlertCircle : type === 'success' ? CheckCircle2 : Info;

  return (
    <div
      role={type === 'error' ? 'alert' : 'status'}
      className={`flex items-start justify-between gap-3 rounded-2xl border px-5 py-4 text-lg font-semibold ${styles[type] || styles.info}`}
    >
      <div className="flex items-start gap-3">
        <Icon className="mt-1 h-6 w-6 shrink-0" aria-hidden="true" />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="rounded-lg px-2 py-0.5 text-base font-bold underline hover:opacity-80"
        >
          Dismiss
        </button>
      )}
    </div>
  );
}
