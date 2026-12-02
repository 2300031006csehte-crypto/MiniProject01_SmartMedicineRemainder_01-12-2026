export default function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="rounded-3xl border-2 border-dashed border-[#D8D2F4] bg-white/80 p-10 text-center">
      {Icon && (
        <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-[#EEF5FF] text-[#5B4BB7]">
          <Icon className="h-8 w-8" aria-hidden="true" />
        </div>
      )}
      <h3 className="text-xl font-bold text-[#26344A]">{title}</h3>
      <p className="mx-auto mt-2 max-w-md text-lg text-[#50607A]">{description}</p>
      {action && <div className="mt-6 flex justify-center">{action}</div>}
    </div>
  );
}
