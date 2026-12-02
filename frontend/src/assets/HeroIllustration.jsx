export default function HeroIllustration() {
  return (
    <svg
      viewBox="0 0 460 360"
      className="w-full max-w-md mx-auto drop-shadow-sm"
      role="img"
      aria-label="Friendly healthcare illustration showing a pill organizer, clock, and heart"
    >
      <defs>
        <linearGradient id="bgBlob" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#EEF5FF" />
          <stop offset="55%" stopColor="#F5DDF0" />
          <stop offset="100%" stopColor="#F8F7FF" />
        </linearGradient>
      </defs>
      <rect x="24" y="20" width="412" height="320" rx="48" fill="url(#bgBlob)" />
      {/* Soft Calendar / Schedule Card */}
      <rect x="64" y="68" width="230" height="214" rx="28" fill="#FFFFFF" stroke="#E2DCF8" strokeWidth="3" />
      <rect x="64" y="68" width="230" height="54" rx="28" fill="#A99BEA" />
      <rect x="64" y="98" width="230" height="24" fill="#A99BEA" />
      <circle cx="110" cy="95" r="8" fill="#FFFFFF" />
      <circle cx="248" cy="95" r="8" fill="#FFFFFF" />

      {/* Checklist Rows */}
      <rect x="92" y="146" width="28" height="28" rx="9" fill="#EEF5FF" stroke="#A9C9F5" strokeWidth="2.5" />
      <path d="M99 160l6 6 10-12" fill="none" stroke="#26344A" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="134" y="152" width="128" height="14" rx="7" fill="#E6E1FB" />

      <rect x="92" y="192" width="28" height="28" rx="9" fill="#F5DDF0" stroke="#A99BEA" strokeWidth="2.5" />
      <path d="M99 206l6 6 10-12" fill="none" stroke="#26344A" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="134" y="198" width="104" height="14" rx="7" fill="#DCEAFF" />

      <rect x="92" y="238" width="28" height="28" rx="9" fill="#F8F7FF" stroke="#A99BEA" strokeWidth="2.5" />
      <rect x="134" y="244" width="118" height="14" rx="7" fill="#F5DDF0" />

      {/* Friendly Clock Badge */}
      <circle cx="342" cy="145" r="64" fill="#FFFFFF" stroke="#A9C9F5" strokeWidth="4" />
      <circle cx="342" cy="145" r="48" fill="#EEF5FF" />
      <path d="M342 115v32l22 13" fill="none" stroke="#26344A" strokeWidth="4.5" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="342" cy="145" r="5" fill="#A99BEA" />

      {/* Soft Capsule & Heart Pill */}
      <g transform="translate(278 230) rotate(-15)">
        <rect x="0" y="0" width="96" height="44" rx="22" fill="#FFFFFF" stroke="#A99BEA" strokeWidth="3" />
        <path d="M48 0h26a22 22 0 0 1 0 44H48z" fill="#A99BEA" />
      </g>
      <circle cx="378" cy="272" r="28" fill="#F5DDF0" stroke="#FFFFFF" strokeWidth="4" />
      <path
        d="M378 285s-13-8.5-13-17a7.5 7.5 0 0 1 13-5 7.5 7.5 0 0 1 13 5c0 8.5-13 17-13 17z"
        fill="#A99BEA"
      />
    </svg>
  );
}
