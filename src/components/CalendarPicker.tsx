import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Transaction } from '../types/finance';
import { formatPeriodLabel } from '../utils/format';

interface CalendarPickerProps {
  period: string;
  transactions: Transaction[];
  onSelectPeriod: (period: string) => void;
}

export const CalendarPicker: React.FC<CalendarPickerProps> = ({
  period,
  transactions,
  onSelectPeriod,
}) => {
  const [open, setOpen] = useState(false);
  const [viewYear, setViewYear] = useState(2026);
  const [viewMonth, setViewMonth] = useState(12);
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (period !== 'Q4-2026' && /^\d{4}-\d{2}/.test(period)) {
      const [y, m] = period.split('-').map(Number);
      if (y && m) {
        setViewYear(y);
        setViewMonth(m);
      }
    }
  }, [period]);

  useEffect(() => {
    const handleOutside = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', handleOutside);
    document.addEventListener('keydown', handleEsc);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('keydown', handleEsc);
    };
  }, []);

  const txDates = useMemo(() => new Set(transactions.map((t) => t.date)), [transactions]);

  const ym = `${viewYear}-${String(viewMonth).padStart(2, '0')}`;
  const daysInMonth = new Date(viewYear, viewMonth, 0).getDate();
  const firstDay = new Date(viewYear, viewMonth - 1, 1).getDay();
  const offset = (firstDay + 6) % 7;

  const handlePrevMonth = () => {
    if (viewMonth === 1) {
      setViewMonth(12);
      setViewYear((y) => Math.max(2024, y - 1));
    } else {
      setViewMonth((m) => m - 1);
    }
  };

  const handleNextMonth = () => {
    if (viewMonth === 12) {
      setViewMonth(1);
      setViewYear((y) => Math.min(2028, y + 1));
    } else {
      setViewMonth((m) => m + 1);
    }
  };

  const desktopLabel = formatPeriodLabel(period, false);
  const mobileLabel = formatPeriodLabel(period, true);

  return (
    <div ref={rootRef} className="relative">
      <button
        type="button"
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex items-center gap-gutter-xs lg:gap-gutter-sm bg-light-surface-container-low hover:bg-light-surface-container border border-light-outline-variant rounded px-gutter-sm py-gutter-xs text-label-sm lg:text-label-md font-label text-light-on-surface transition-colors duration-state-change whitespace-nowrap shrink-0"
      >
        <span className="material-symbols-outlined text-body-md lg:text-title-md text-light-primary" aria-hidden="true">
          calendar_month
        </span>
        <span className="hidden sm:inline tabular-nums">{desktopLabel}</span>
        <span className="sm:hidden tabular-nums">{mobileLabel}</span>
        <span className="material-symbols-outlined text-body-sm lg:text-body-md text-light-on-surface-variant" aria-hidden="true">
          expand_more
        </span>
      </button>

      {open && (
        <div
          role="dialog"
          aria-label="Chọn ngày, tháng, năm"
          className="absolute right-0 mt-gutter-xs w-72 sm:w-80 bg-light-surface-container-lowest border border-light-outline-variant rounded-md shadow-lg p-gutter-sm sm:p-gutter-md z-50 flex flex-col gap-gutter-sm"
        >
          <div className="flex items-center justify-between gap-gutter-xs">
            <button
              type="button"
              aria-label="Tháng trước"
              onClick={handlePrevMonth}
              className="w-7 h-7 rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container-low inline-flex items-center justify-center text-light-on-surface"
            >
              <span className="material-symbols-outlined text-body-md" aria-hidden="true">chevron_left</span>
            </button>
            <div className="flex items-center gap-gutter-xs">
              <label htmlFor="cal-month-select" className="sr-only">Chọn tháng</label>
              <select
                id="cal-month-select"
                value={String(viewMonth).padStart(2, '0')}
                onChange={(e) => setViewMonth(Number(e.target.value))}
                className="rounded bg-light-surface-container-low border border-light-outline-variant text-label-sm font-label text-light-on-surface py-gutter-xs pl-gutter-sm pr-gutter-md"
              >
                {Array.from({ length: 12 }, (_, idx) => {
                  const val = String(idx + 1).padStart(2, '0');
                  return (
                    <option key={val} value={val}>
                      Tháng {idx + 1}
                    </option>
                  );
                })}
              </select>
              <label htmlFor="cal-year-select" className="sr-only">Chọn năm</label>
              <select
                id="cal-year-select"
                value={String(viewYear)}
                onChange={(e) => setViewYear(Number(e.target.value))}
                className="rounded bg-light-surface-container-low border border-light-outline-variant text-label-sm font-label text-light-on-surface py-gutter-xs pl-gutter-sm pr-gutter-md font-mono"
              >
                <option value="2025">2025</option>
                <option value="2026">2026</option>
                <option value="2027">2027</option>
              </select>
            </div>
            <button
              type="button"
              aria-label="Tháng sau"
              onClick={handleNextMonth}
              className="w-7 h-7 rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container-low inline-flex items-center justify-center text-light-on-surface"
            >
              <span className="material-symbols-outlined text-body-md" aria-hidden="true">chevron_right</span>
            </button>
          </div>

          <div className="grid grid-cols-7 gap-gutter-xs text-center">
            <span className="font-label text-label-sm text-light-on-surface-variant">T2</span>
            <span className="font-label text-label-sm text-light-on-surface-variant">T3</span>
            <span className="font-label text-label-sm text-light-on-surface-variant">T4</span>
            <span className="font-label text-label-sm text-light-on-surface-variant">T5</span>
            <span className="font-label text-label-sm text-light-on-surface-variant">T6</span>
            <span className="font-label text-label-sm text-light-on-surface-variant">T7</span>
            <span className="font-label text-label-sm text-light-error">CN</span>
          </div>

          <div className="grid grid-cols-7 gap-gutter-xs">
            {Array.from({ length: offset }).map((_, i) => (
              <span key={`empty-${i}`} />
            ))}
            {Array.from({ length: daysInMonth }, (_, idx) => {
              const d = idx + 1;
              const iso = `${ym}-${String(d).padStart(2, '0')}`;
              const hasTx = txDates.has(iso);
              const isSelectedDay = period === iso;
              const isWholeMonth = period === ym;

              return (
                <button
                  key={iso}
                  type="button"
                  onClick={() => {
                    onSelectPeriod(iso);
                    setOpen(false);
                  }}
                  className={`h-8 rounded flex flex-col items-center justify-center font-mono text-mono-sm tabular-nums transition-colors duration-state-change ${
                    isSelectedDay
                      ? 'bg-light-primary text-light-on-primary font-semibold'
                      : isWholeMonth
                      ? 'bg-light-surface-container-low text-light-on-surface hover:bg-light-surface-container'
                      : 'text-light-on-surface hover:bg-light-surface-container-low'
                  }`}
                >
                  <span>{d}</span>
                  <span
                    className={`w-1 h-1 rounded-full ${
                      hasTx ? (isSelectedDay ? 'bg-light-on-primary' : 'bg-light-primary') : 'bg-transparent'
                    }`}
                  />
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-gutter-xs pt-gutter-xs border-t border-light-outline-variant">
            <button
              type="button"
              onClick={() => {
                onSelectPeriod(ym);
                setOpen(false);
              }}
              className="px-gutter-sm py-gutter-xs rounded bg-light-primary text-light-on-primary font-label text-label-sm hover:bg-light-primary-container"
            >
              Xem cả tháng
            </button>
            <div className="flex items-center gap-gutter-xs">
              <button
                type="button"
                onClick={() => {
                  onSelectPeriod('Q4-2026');
                  setOpen(false);
                }}
                className={`px-gutter-sm py-gutter-xs rounded border font-label text-label-sm ${
                  period === 'Q4-2026'
                    ? 'border-light-primary bg-light-secondary-container/50 text-light-primary'
                    : 'border-light-outline-variant text-light-on-surface hover:bg-light-surface-container-low'
                }`}
              >
                Quý 4/2026
              </button>
              <button
                type="button"
                onClick={() => {
                  setViewYear(2026);
                  setViewMonth(12);
                  onSelectPeriod('2026-12-13');
                  setOpen(false);
                }}
                className="px-gutter-sm py-gutter-xs rounded border border-light-outline-variant text-light-on-surface font-label text-label-sm hover:bg-light-surface-container-low"
              >
                13/12/2026
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
