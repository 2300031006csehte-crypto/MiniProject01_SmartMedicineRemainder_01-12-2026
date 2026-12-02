export default function Button({
  children,
  variant = 'primary',
  size = 'md',
  className = '',
  type = 'button',
  ...props
}) {
  const variants = {
    primary: 'bg-[#A99BEA] hover:bg-[#9686E2] text-[#1D273B] shadow-sm',
    secondary: 'bg-[#A9C9F5] hover:bg-[#93B9EE] text-[#1D273B] shadow-sm',
    highlight: 'bg-[#F5DDF0] hover:bg-[#ECC9E5] text-[#26344A] shadow-sm',
    outline: 'bg-white hover:bg-[#EEF5FF] text-[#26344A] border-2 border-[#D8D2F4]',
    danger: 'bg-[#FDE2E4] hover:bg-[#F9C6CB] text-[#7D1D29] border border-[#F5B7BD]',
    success: 'bg-[#DCF5E7] hover:bg-[#C6EDD7] text-[#165B3A] border border-[#B0E4C8]',
  };

  const sizes = {
    sm: 'px-4 py-2.5 text-base min-h-[44px]',
    md: 'px-6 py-3 text-lg min-h-[50px]',
    lg: 'px-8 py-4 text-xl min-h-[56px]',
  };

  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center gap-2.5 rounded-2xl font-bold transition-colors duration-150 disabled:opacity-55 disabled:cursor-not-allowed ${variants[variant] || variants.primary} ${sizes[size] || sizes.md} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
