import Button from './Button';

export default function ConfirmModal({
  open,
  title,
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  confirmVariant = 'danger',
  loading = false,
  onConfirm,
  onCancel,
}) {
  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-[#26344A]/45 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-modal-title"
    >
      <div className="my-auto w-full max-w-md max-h-[90dvh] overflow-y-auto rounded-3xl bg-white p-6 sm:p-7 shadow-xl border border-[#E5E1F8]">
        <h3 id="confirm-modal-title" className="text-2xl font-extrabold text-[#26344A]">
          {title}
        </h3>
        <p className="mt-3 text-lg text-[#4B5B73] break-words">{message}</p>
        <div className="mt-7 flex flex-wrap justify-end gap-3">
          <Button variant="outline" onClick={onCancel} disabled={loading}>
            {cancelLabel}
          </Button>
          <Button variant={confirmVariant} onClick={onConfirm} disabled={loading}>
            {loading ? 'Please wait...' : confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
