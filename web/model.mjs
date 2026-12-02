/** Describe a divider position in terms of the visible edition on each side. */
export function splitState(value) {
  const number = Number(value);
  const early = Number.isFinite(number) ? Math.max(0, Math.min(100, Math.round(number))) : 50;
  return { early, late: 100 - early, description: `${early}% 1884, ${100 - early}% 1890` };
}
