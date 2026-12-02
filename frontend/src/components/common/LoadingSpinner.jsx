export default function LoadingSpinner({ label = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-10" role="status" aria-live="polite">
      <div className="h-10 w-10 animate-spin rounded-full border-4 border-[#E5E1F8] border-t-[#7A68D8]" />
      <p className="text-lg font-semibold text-[#4B5B73]">{label}</p>
    </div>
  );
}
