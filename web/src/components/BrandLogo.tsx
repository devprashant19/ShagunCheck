export function BrandLogo({ size = 40 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 128 128" fill="none" aria-hidden="true">
      <rect width="128" height="128" rx="28" fill="#034f46" />
      <path
        d="M64 16L102 31V62C102 86.5 85.4 107.2 64 114C42.6 107.2 26 86.5 26 62V31L64 16Z"
        fill="#ffffeb"
        stroke="#ffa946"
        strokeWidth="5"
      />
      <path d="M64 28L91 39V61C91 79.4 79.2 95.3 64 101C48.8 95.3 37 79.4 37 61V39L64 28Z" fill="#034f46" />
      <circle cx="64" cy="46" r="8" fill="#ffa946" />
      <path
        d="M49 69L59.5 79.5L80 57"
        stroke="#ffffeb"
        strokeWidth="7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="96" cy="30" r="10" fill="#ff6c4c" stroke="#ffffeb" strokeWidth="3" />
    </svg>
  );
}
