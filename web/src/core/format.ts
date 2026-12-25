export const season = (y: number) => `${y}/${String(y + 1).slice(-2)}`;
export const num = (v: number | null | undefined, d = 0) => v == null ? null : v.toLocaleString(undefined, { maximumFractionDigits: d, minimumFractionDigits: d });
