import React from 'react';
import { CategoryBreakdownItem } from '../utils/analytics';
import { formatShortVND, formatVND } from '../utils/format';

interface SpendingStructureCardProps {
  categories: CategoryBreakdownItem[];
  totalExpense: number;
  selectedCategory: string;
  onSelectCategory: (catId: string) => void;
  onClearFilter: () => void;
  onOpenAddCategory: () => void;
}

export const SpendingStructureCard: React.FC<SpendingStructureCardProps> = ({
  categories,
  totalExpense,
  selectedCategory,
  onSelectCategory,
  onClearFilter,
  onOpenAddCategory,
}) => {
  const activeCat = selectedCategory !== 'all' ? categories.find((c) => c.id === selectedCategory) : null;
  const centerLabel = activeCat ? activeCat.name : 'Tổng chi';
  const displayTotal = activeCat ? activeCat.amount : totalExpense;

  const cx = 110;
  const cy = 110;
  const r = 78;
  const circumference = 2 * Math.PI * r;

  let runningOffset = 0;
  const segments = categories
    .filter((c) => c.amount > 0 && totalExpense > 0)
    .map((c) => {
      const frac = c.amount / totalExpense;
      const dash = frac * circumference;
      const offset = runningOffset;
      runningOffset += dash;
      return { ...c, dash, offset };
    });

  return (
    <section
      id="sec-structure"
      className="scroll-mt-24 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md lg:p-gutter-lg flex flex-col gap-gutter-md"
    >
      <header className="flex flex-wrap items-center justify-between gap-gutter-sm">
        <div>
          <h2 className="font-body text-title-lg lg:text-headline-sm text-light-on-surface">
            Cơ cấu chi tiêu theo danh mục
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Nhấp vào một danh mục để lọc nhanh lịch sử chi tiêu
          </p>
        </div>
        <div className="flex items-center gap-gutter-xs shrink-0">
          {selectedCategory !== 'all' && (
            <button
              type="button"
              onClick={onClearFilter}
              className="px-gutter-sm py-gutter-xs rounded border border-light-outline-variant text-label-sm lg:text-label-md font-label text-light-primary hover:bg-light-surface-container-low"
            >
              Bỏ lọc danh mục
            </button>
          )}
          <button
            type="button"
            onClick={onOpenAddCategory}
            className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded bg-light-surface-container-low border border-light-outline-variant text-label-sm lg:text-label-md font-label text-light-primary hover:bg-light-surface-container transition-colors duration-state-change"
          >
            <span className="material-symbols-outlined text-body-md" aria-hidden="true">add</span>
            <span>Thêm danh mục</span>
          </button>
        </div>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-12 gap-gutter-md lg:gap-gutter-lg items-center">
        <div className="md:col-span-5 flex items-center justify-center relative">
          <svg
            viewBox="0 0 220 220"
            className="w-44 h-44 lg:w-52 lg:h-52"
            role="img"
            aria-label="Biểu đồ cơ cấu chi tiêu"
          >
            <circle cx={cx} cy={cy} r={r} fill="none" stroke="#E8ECF5" strokeWidth="24" />
            {segments.map((seg) => {
              const isSelected = selectedCategory === seg.id;
              const dimmed = selectedCategory !== 'all' && !isSelected;
              return (
                <circle
                  key={seg.id}
                  cx={cx}
                  cy={cy}
                  r={r}
                  fill="none"
                  stroke={seg.hex}
                  strokeWidth={isSelected ? 28 : 24}
                  strokeDasharray={`${seg.dash} ${circumference}`}
                  strokeDashoffset={-seg.offset}
                  transform={`rotate(-90 ${cx} ${cy})`}
                  opacity={dimmed ? 0.35 : 1}
                  className="cursor-pointer transition-opacity duration-state-change"
                  onClick={() => onSelectCategory(selectedCategory === seg.id ? 'all' : seg.id)}
                />
              );
            })}
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none text-center px-gutter-md">
            <span className="font-label text-label-sm text-light-on-surface-variant max-w-[120px] truncate">
              {centerLabel}
            </span>
            <span className="font-mono text-mono-md text-light-on-surface tabular-nums">
              {formatShortVND(displayTotal)} ₫
            </span>
          </div>
        </div>

        <div className="md:col-span-7 flex flex-col gap-gutter-xs">
          {categories.map((c) => {
            const active = selectedCategory === c.id;
            return (
              <button
                key={c.id}
                type="button"
                onClick={() => onSelectCategory(active ? 'all' : c.id)}
                className={`w-full flex flex-col gap-gutter-xs px-gutter-sm py-gutter-sm rounded border text-left transition-colors duration-state-change ${
                  active
                    ? 'bg-light-surface-container-low border-light-primary'
                    : 'bg-light-surface-container-lowest border-light-outline-variant hover:bg-light-surface-container-low'
                }`}
              >
                <div className="w-full flex items-center justify-between gap-gutter-sm">
                  <div className="flex items-center gap-gutter-sm min-w-0">
                    <span className="w-6 h-6 rounded bg-light-surface-container flex items-center justify-center shrink-0">
                      <span className={`material-symbols-outlined text-body-md ${c.colorClass}`} aria-hidden="true">
                        {c.icon}
                      </span>
                    </span>
                    <div className="min-w-0">
                      <p className="font-body text-body-md text-light-on-surface truncate">{c.name}</p>
                      <p className="font-label text-label-sm text-light-on-surface-variant">{c.count} giao dịch</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-gutter-sm shrink-0">
                    <span className="px-gutter-xs py-gutter-xs rounded bg-light-surface-container font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
                      {c.pct}%
                    </span>
                    <span className="font-mono text-mono-md text-light-on-surface tabular-nums">
                      {formatVND(c.amount)}
                    </span>
                  </div>
                </div>
                <div className="w-full h-1 rounded-full bg-light-surface-container overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-state-change"
                    style={{ width: `${c.pct}%`, backgroundColor: c.hex }}
                  />
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </section>
  );
};
