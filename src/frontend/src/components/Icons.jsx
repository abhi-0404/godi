export function Logo({ size = 40 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" role="img" aria-label="गोदी">
      <circle cx="32" cy="32" r="31" fill="#1b1f4b" />
      <path d="M41 10a15 15 0 1 0 11 23 12.5 12.5 0 0 1-11-23z" fill="#ffd27a" />
      <circle cx="30" cy="35" r="8" fill="#ffe3c2" />
      <path d="M26 33c1.5 1.4 3 1.4 4 0M32 33c1.5 1.4 3 1.4 4 0" stroke="#7a4a1f" strokeWidth="1.2" fill="none" strokeLinecap="round" />
      <path d="M8 40h48c0 11-10.5 19-24 19S8 51 8 40z" fill="#f28c28" />
      <path d="M14 46c6 4 30 4 36 0" stroke="#ffd9a6" strokeWidth="2" fill="none" strokeLinecap="round" />
    </svg>
  );
}

// Foot: warm = orange with heat waves, cold = blue with snowflake
export function FootIcon({ warm, size = 64 }) {
  const color = warm ? "#e8731a" : "#2f6fd0";
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <path
        d="M24 8c5-2 11 0 12 7 1 6-1 10-1 16 0 5 2 7 2 12 0 6-4 11-11 11s-9-5-9-10c0-6 3-9 3-15 0-6-1-18 4-21z"
        fill={color}
      />
      <circle cx="40" cy="14" r="3.4" fill={color} />
      <circle cx="46" cy="21" r="3" fill={color} />
      <circle cx="48" cy="29" r="2.6" fill={color} />
      <circle cx="47" cy="36" r="2.3" fill={color} />
      {warm ? (
        <g stroke="#ffb454" strokeWidth="2.6" fill="none" strokeLinecap="round">
          <path d="M8 18c3-3-3-5 0-8M14 24c3-3-3-5 0-8" />
        </g>
      ) : (
        <g stroke="#9cc4ff" strokeWidth="2.4" strokeLinecap="round">
          <path d="M10 10v16M2 18h16M4.5 12.5l11 11M15.5 12.5l-11 11" />
        </g>
      )}
    </svg>
  );
}

export function BottleIcon({ good, size = 64 }) {
  const color = good ? "#1d8a4a" : "#c62828";
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <rect x="24" y="4" width="16" height="9" rx="3" fill={color} />
      <path d="M26 13h12l3 7v32a6 6 0 0 1-6 6H29a6 6 0 0 1-6-6V20z" fill="#fff" stroke={color} strokeWidth="3" />
      <rect x="23" y={good ? 28 : 44} width="18" height={good ? 28 : 12} rx="2" fill={color} opacity="0.35" />
      {good ? (
        <path d="M27 38l4 4 7-8" stroke={color} strokeWidth="3.4" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      ) : (
        <path d="M28 33l8 12M36 33l-8 12" stroke={color} strokeWidth="3.4" strokeLinecap="round" />
      )}
    </svg>
  );
}

export function SleepIcon({ sleepy, size = 64 }) {
  const color = sleepy ? "#c62828" : "#1d8a4a";
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="32" cy="34" r="22" fill="#ffe3c2" stroke={color} strokeWidth="3" />
      {sleepy ? (
        <>
          <path d="M20 32c2 2 6 2 8 0M36 32c2 2 6 2 8 0" stroke="#5a3a1a" strokeWidth="2.6" fill="none" strokeLinecap="round" />
          <path d="M48 8h8l-8 9h8" stroke={color} strokeWidth="2.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M40 4h6l-6 7h6" stroke={color} strokeWidth="2.2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </>
      ) : (
        <>
          <circle cx="24" cy="32" r="3" fill="#5a3a1a" />
          <circle cx="40" cy="32" r="3" fill="#5a3a1a" />
        </>
      )}
      <path d={sleepy ? "M26 46h12" : "M24 44c4 5 12 5 16 0"} stroke="#5a3a1a" strokeWidth="2.6" fill="none" strokeLinecap="round" />
    </svg>
  );
}

export function MicIcon({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="9" y="2" width="6" height="12" rx="3" />
      <path d="M5 11a7 7 0 0 0 14 0M12 18v4M8 22h8" />
    </svg>
  );
}

export function SpeakerIcon({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 9v6h4l5 4V5L8 9z" fill="currentColor" />
      <path d="M16 8.5a5 5 0 0 1 0 7M18.5 6a8.5 8.5 0 0 1 0 12" />
    </svg>
  );
}

export function PhoneIcon({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
      <path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11 11 0 0 0 3.5.56 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.2.2 2.4.56 3.5a1 1 0 0 1-.25 1z" />
    </svg>
  );
}

export function MotherIcon({ size = 56 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="26" cy="16" r="9" fill="#ffd9b3" />
      <path d="M14 14c2-9 20-11 24 0-6-3-17-3-24 0z" fill="#3b2a20" />
      <path d="M8 58c0-16 6-26 18-26s18 10 18 26z" fill="#e8731a" />
      <circle cx="46" cy="36" r="7" fill="#ffe3c2" />
      <path d="M36 44c4-5 18-5 24 0v6c-6 4-18 4-24 0z" fill="#f6b45c" />
    </svg>
  );
}

export function AshaIcon({ size = 56 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="32" cy="17" r="10" fill="#ffd9b3" />
      <path d="M21 15c1-9 21-9 22 0-6-3-16-3-22 0z" fill="#2b2118" />
      <path d="M10 60c0-17 8-28 22-28s22 11 22 28z" fill="#2f6fd0" />
      <path d="M32 36v18M23 45h18" stroke="#fff" strokeWidth="4" strokeLinecap="round" />
    </svg>
  );
}

export function StatusDot({ color, size = 12 }) {
  return <span className="dot" style={{ background: color, width: size, height: size }} aria-hidden="true" />;
}
