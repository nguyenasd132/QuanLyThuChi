export function formatVND(amount: number): string {
  return new Intl.NumberFormat('vi-VN').format(Math.round(amount)) + ' ₫';
}

export function formatShortVND(amount: number): string {
  if (amount >= 1_000_000) {
    return (amount / 1_000_000).toFixed(1).replace('.0', '') + 'tr';
  }
  if (amount >= 1_000) {
    return Math.round(amount / 1_000) + 'k';
  }
  return String(Math.round(amount));
}

export function formatDateVN(isoDate: string): string {
  const parts = isoDate.split('-');
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}/${parts[1]}/${parts[0]}`;
}

export function formatPeriodLabel(period: string, compact = false): string {
  if (period === 'Q4-2026') {
    return 'Quý 4/2026';
  }
  if (period.length === 10) {
    return formatDateVN(period);
  }
  const parts = period.split('-');
  if (parts.length === 2) {
    return `${compact ? 'T' : 'Tháng '}${Number(parts[1])}/${parts[0]}`;
  }
  return period;
}

const VN_WEEKDAYS = ['Chủ nhật', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7'];

export function formatDateGroupLabel(isoDate: string): string {
  const parts = isoDate.split('-').map(Number);
  if (parts.length !== 3 || parts.some(Number.isNaN)) return formatDateVN(isoDate);
  const dt = new Date(parts[0], parts[1] - 1, parts[2]);
  const weekday = VN_WEEKDAYS[dt.getDay()] || '';
  return `${weekday}, ${formatDateVN(isoDate)}`;
}

