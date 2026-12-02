const STATUS_STYLES = {
  pending: 'bg-[#EEF5FF] text-[#284B82] border-[#A9C9F5]',
  taken: 'bg-[#DCF5E7] text-[#165B3A] border-[#9AD8B6]',
  missed: 'bg-[#FDE2E4] text-[#8B1E2B] border-[#F4B4BB]',
  skipped: 'bg-[#F5DDF0] text-[#6B2D5C] border-[#E0B3D6]',
  snoozed: 'bg-[#FFF3D6] text-[#7A5200] border-[#F2D184]',
  active: 'bg-[#DCF5E7] text-[#165B3A] border-[#9AD8B6]',
  completed: 'bg-[#EEF5FF] text-[#284B82] border-[#A9C9F5]',
  paused: 'bg-[#F5DDF0] text-[#6B2D5C] border-[#E0B3D6]',
  accepted: 'bg-[#DCF5E7] text-[#165B3A] border-[#9AD8B6]',
  revoked: 'bg-[#FDE2E4] text-[#8B1E2B] border-[#F4B4BB]',
};

const LABELS = {
  pending: 'Pending',
  taken: 'Taken',
  missed: 'Missed',
  skipped: 'Skipped',
  snoozed: 'Snoozed',
  active: 'Active',
  completed: 'Completed',
  paused: 'Paused',
  accepted: 'Accepted',
  revoked: 'Revoked',
};

export default function StatusBadge({ status }) {
  const key = (status || 'pending').toLowerCase();
  const style = STATUS_STYLES[key] || STATUS_STYLES.pending;
  const label = LABELS[key] || status;
  return (
    <span
      className={`inline-flex items-center rounded-full border px-3.5 py-1 text-base font-bold ${style}`}
    >
      {label}
    </span>
  );
}
