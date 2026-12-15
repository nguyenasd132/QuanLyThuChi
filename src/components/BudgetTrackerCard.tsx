import React, { useState } from 'react';
import { BudgetMap } from '../types/finance';
import { CategoryBreakdownItem } from '../utils/analytics';
import { formatVND } from '../utils/format';

interface BudgetTrackerCardProps {
  categories: CategoryBreakdownItem[];
  budgets: BudgetMap;
  onUpdateBudget: (catId: string, newLimit: number) => void;
}

export const BudgetTrackerCard: React.FC<BudgetTrackerCardProps> = ({
  categories,
  budgets,
  onUpdateBudget,
}) => {
  const [editMode, setEditMode] = useState(false);

  const totalLimit = categories.reduce((sum, c) => sum + c.limit, 0);
  const totalSpent = categories.reduce((sum, c) => sum + c.amount, 0);
  const totalDiff = totalLimit - totalSpent;

  return (
    <section
      id="sec-budget"
      className="scroll-mt-24 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md lg:p-gutter-lg flex flex-col gap-gutter-md"
    >
      <header className="flex flex-wrap items-center justify-between gap-gutter-sm">
        <div>
          <h2 className="font-body text-title-lg lg:text-headline-sm text-light-on-surface">
            Theo dõi ngân sách danh mục
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            So sánh chi tiêu thực tế với hạn mức tháng đã đặt (vạch cảnh báo 80%)
          </p>
        </div>
        <button
          type="button"
          onClick={() => setEditMode((prev) => !prev)}
          className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded border border-light-outline-variant text-label-md font-label text-light-on-surface hover:bg-light-surface-container-low transition-colors duration-state-change"
        >
          <span className="material-symbols-outlined text-title-md" aria-hidden="true">tune</span>
          <span>{editMode ? 'Xong' : 'Chỉnh hạn mức'}</span>
        </button>
      </header>

      <div className="p-gutter-sm rounded bg-light-surface-container-low border border-light-outline-variant flex flex-wrap items-center justify-between gap-gutter-sm">
        <div className="flex items-center gap-gutter-sm">
          <span className="material-symbols-outlined text-title-md text-light-primary" aria-hidden="true">shield</span>
          <span className="font-body text-body-sm text-light-on-surface">
            Đã dùng {formatVND(totalSpent)} / {formatVND(totalLimit)}
          </span>
        </div>
        <span className={`font-mono text-mono-sm tabular-nums ${totalDiff >= 0 ? 'text-success' : 'text-light-error'}`}>
          {totalDiff >= 0 ? `Còn lại: ${formatVND(totalDiff)}` : `Vượt tổng: ${formatVND(Math.abs(totalDiff))}`}
        </span>
      </div>

      <div className="flex flex-col gap-gutter-md">
        {categories.map((c) => {
          const pct = c.budgetPct;
          const barPct = Math.min(100, pct);
          const diff = c.limit - c.amount;

          let statusLabel = `An toàn (${pct}%)`;
          let badgeClass = 'bg-success-container text-on-success-container';
          let barColorClass = 'bg-success';

          if (pct > 100) {
            statusLabel = `Vượt ${pct - 100}%`;
            badgeClass = 'bg-light-error-container text-light-on-error-container';
            barColorClass = 'bg-light-error';
          } else if (pct >= 80) {
            statusLabel = 'Sắp chạm ngưỡng';
            badgeClass = 'bg-warning-container text-on-warning-container';
            barColorClass = 'bg-warning';
          }

          return (
            <div key={c.id} className="flex flex-col gap-gutter-xs">
              <div className="flex flex-wrap items-center justify-between gap-gutter-sm">
                <div className="flex items-center gap-gutter-sm">
                  <span className="material-symbols-outlined text-title-md text-light-on-surface-variant" aria-hidden="true">
                    {c.icon}
                  </span>
                  <span className="font-title text-title-md text-light-on-surface">{c.name}</span>
                  <span
                    role="status"
                    className={`inline-flex items-center px-gutter-sm py-gutter-xs rounded-full border border-light-outline-variant ${badgeClass}`}
                  >
                    <span className="font-label text-label-sm">{statusLabel}</span>
                  </span>
                </div>
                <span className="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
                  {formatVND(c.amount)} / {formatVND(c.limit)}
                </span>
              </div>

              <div className="relative w-full h-2 rounded-full bg-light-surface-container overflow-hidden">
                <div className={`h-full rounded-full transition-all duration-state-change ${barColorClass}`} style={{ width: `${barPct}%` }} />
                <div
                  className="absolute top-0 bottom-0 w-px bg-light-on-surface-variant/50"
                  style={{ left: '80%' }}
                  title="Ngưỡng cảnh báo 80%"
                />
              </div>

              <div className="flex items-center justify-between text-label-sm font-label">
                <span className="text-light-on-surface-variant">{pct}% hạn mức</span>
                <span className={diff >= 0 ? 'text-success' : 'text-light-error'}>
                  {diff >= 0 ? `Còn ${formatVND(diff)}` : `Vượt ${formatVND(Math.abs(diff))}`}
                </span>
              </div>

              {editMode && (
                <div className="flex items-center gap-gutter-xs mt-gutter-xs">
                  <label htmlFor={`budget-input-${c.id}`} className="text-body-sm text-light-on-surface-variant">
                    Hạn mức tháng:
                  </label>
                  <input
                    id={`budget-input-${c.id}`}
                    type="number"
                    step="100000"
                    min="100000"
                    value={budgets[c.id] || 1000000}
                    onChange={(e) => {
                      const val = Math.max(100000, Number(e.target.value) || 100000);
                      onUpdateBudget(c.id, val);
                    }}
                    className="w-40 px-gutter-sm py-gutter-xs rounded border border-light-outline-variant font-mono text-mono-sm text-light-on-surface bg-light-surface-container-lowest focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
                  />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
};
