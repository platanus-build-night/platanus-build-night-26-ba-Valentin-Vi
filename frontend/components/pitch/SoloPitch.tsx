import type { MatchFormat } from "@/types";

// ── Formation data ─────────────────────────────────────────────────────────────
// Each entry is an [x, y] coordinate in the 400×580 viewBox.
// Positions are ordered GK → DEF → MID → FWD (bottom half of pitch).

const FORMATIONS: Record<MatchFormat, [number, number][]> = {
  "5v5": [
    [200, 515],             // GK
    [125, 435], [275, 435], // DEF
    [200, 360],             // MID
    [200, 300],             // FWD
  ],
  "7v7": [
    [200, 515],                             // GK
    [115, 450], [285, 450],                 // DEF
    [100, 375], [200, 365], [300, 375],     // MID
    [200, 300],                             // FWD
  ],
  "11v11": [
    [200, 515],                                           // GK
    [75, 458], [148, 458], [252, 458], [325, 458],       // DEF
    [75, 388], [148, 388], [252, 388], [325, 388],       // MID
    [145, 318], [255, 318],                               // FWD
  ],
};

// ── Slot colours ───────────────────────────────────────────────────────────────
const SLOT_CONFIRMED = "#ffffff";       // confirmed squad member
const SLOT_CONFIRMED_OPACITY = 0.82;
const SLOT_YOURS = "#3b82f6";           // the open slot you would fill
const SLOT_OPEN_STROKE = "#ffffff";     // remaining unfilled slots (outline only)
const SLOT_OPEN_OPACITY = 0.18;

// ── Component ─────────────────────────────────────────────────────────────────

interface SoloPitchProps {
  format: MatchFormat;
  /** Number of already-confirmed squad members. */
  confirmedCount: number;
}

export function SoloPitch({ format, confirmedCount }: SoloPitchProps) {
  const slots = FORMATIONS[format];

  return (
    <svg
      viewBox="0 0 400 580"
      className="w-full mx-auto"
      style={{ maxHeight: 300 }}
      aria-label="Football pitch"
    >
      {/* ── Pitch background ── */}
      <rect width="400" height="580" fill="#166534" />

      {/* Alternating lawn stripes */}
      {Array.from({ length: 8 }, (_, i) => (
        <rect
          key={i}
          x="20" y={20 + i * 67.5}
          width="360" height="67.5"
          fill={i % 2 === 0 ? "#15803d" : "#166534"}
        />
      ))}

      {/* ── Pitch markings ── */}
      {/* Border */}
      <rect x="20" y="20" width="360" height="540" fill="none" stroke="white" strokeWidth="2" opacity="0.6" />

      {/* Centre line */}
      <line x1="20" y1="290" x2="380" y2="290" stroke="white" strokeWidth="1.5" opacity="0.6" />

      {/* Centre circle + spot */}
      <circle cx="200" cy="290" r="50" fill="none" stroke="white" strokeWidth="1.5" opacity="0.6" />
      <circle cx="200" cy="290" r="3" fill="white" opacity="0.6" />

      {/* Top goal box */}
      <rect x="152" y="8"  width="96"  height="14"  fill="none" stroke="white" strokeWidth="1.5" opacity="0.6" />
      <rect x="133" y="20" width="134" height="38"  fill="none" stroke="white" strokeWidth="1.5" opacity="0.6" />
      <rect x="90"  y="20" width="220" height="92"  fill="none" stroke="white" strokeWidth="1.5" opacity="0.6" />
      <circle cx="200" cy="130" r="3" fill="white" opacity="0.6" />

      {/* Bottom goal box */}
      <rect x="152" y="558" width="96"  height="14"  fill="none" stroke="white" strokeWidth="1.5" opacity="0.6" />
      <rect x="133" y="502" width="134" height="38"  fill="none" stroke="white" strokeWidth="1.5" opacity="0.6" />
      <rect x="90"  y="448" width="220" height="92"  fill="none" stroke="white" strokeWidth="1.5" opacity="0.6" />
      <circle cx="200" cy="450" r="3" fill="white" opacity="0.6" />

      {/* ── Player slots ── */}
      {slots.map(([x, y], i) => {
        if (i < confirmedCount) {
          // Confirmed squad member
          return (
            <circle
              key={i}
              cx={x} cy={y} r={14}
              fill={SLOT_CONFIRMED}
              opacity={SLOT_CONFIRMED_OPACITY}
            />
          );
        }
        if (i === confirmedCount) {
          // Your slot
          return (
            <circle
              key={i}
              cx={x} cy={y} r={14}
              fill={SLOT_YOURS}
            />
          );
        }
        // Remaining open slot
        return (
          <circle
            key={i}
            cx={x} cy={y} r={14}
            fill="none"
            stroke={SLOT_OPEN_STROKE}
            strokeWidth="1.5"
            opacity={SLOT_OPEN_OPACITY}
          />
        );
      })}
    </svg>
  );
}
