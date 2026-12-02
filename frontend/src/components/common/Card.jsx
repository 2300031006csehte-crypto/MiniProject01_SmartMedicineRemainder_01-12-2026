export default function Card({ children, className = '', ...props }) {
  return (
    <div
      className={`min-w-0 bg-white rounded-3xl border border-[#E5E1F8] shadow-soft p-5 sm:p-6 ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
