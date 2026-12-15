/** Presentation only: takes the raw duration, in seconds, before KPI rounding. */
export function formatDuration(seconds: number | null | undefined): string {
  if (seconds == null || !Number.isFinite(seconds) || seconds < 0) return '—';
  if (seconds === 0) return '0 s';
  if (seconds < 60)
    return `${new Intl.NumberFormat('fr-FR', { maximumSignificantDigits: 3 }).format(seconds)} s`;
  const quantum = seconds >= 86400 ? 3600 : 60;
  const rounded = Math.round(seconds / quantum) * quantum;
  const days = Math.floor(rounded / 86400),
    hours = Math.floor((rounded % 86400) / 3600),
    minutes = Math.floor((rounded % 3600) / 60);
  const parts = [
    days ? `${days} j` : '',
    hours ? `${hours} h` : '',
    minutes ? `${minutes} min` : '',
  ].filter(Boolean);
  return `${Math.abs(rounded - seconds) > 1e-7 ? 'environ ' : ''}${parts.join(' ')}`;
}
