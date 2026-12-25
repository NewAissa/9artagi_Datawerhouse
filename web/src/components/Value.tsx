/**
 * 9ARTAGI - Unified value display.
 * NULL remains missing; zero remains a valid statistical value.
 */

export function Value({
  v,
  digits = 0,
  suffix = "",
}: {
  v: number | null | undefined;
  digits?: number;
  suffix?: string;
}) {
  if (v === null || v === undefined || !Number.isFinite(v)) {
    return (
      <span className="nr" aria-label="Data unavailable">
        {"\u2014"}
      </span>
    );
  }

  return (
    <>
      {v.toLocaleString(undefined, {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      })}
      {suffix}
    </>
  );
}
