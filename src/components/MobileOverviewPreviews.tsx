import React from 'react';
import { CategoryMeta, MobileTab, Transaction } from '../types/finance';
import { CategoryBreakdownItem, getCategoryMeta } from '../utils/analytics';
import { formatDateVN, formatVND } from '../utils/format';

interface MobileOverviewPreviewsProps {
  categories: CategoryBreakdownItem[];
  periodTxs: Transaction[];
  expenseCategories: CategoryMeta[];
  incomeCategories: CategoryMeta[];
  onJumpTab: (tab: MobileTab) => void;
  onEditTx: (tx: Transaction) => void;
}

export const MobileOverviewPreviews: React.FC<MobileOverviewPreviewsProps> = ({
  categories,
  periodTxs,
  expenseCategories,
  incomeCategories,
  onJumpTab,
  onEditTx,
}) => {
  const priorityBudgets = [...categories]
    .sort((a, b) => b.budgetPct - a.budgetPct)
    .slice(0, 3);

  const recentTxs = [...periodTxs]
    .sort((a, b) => b.date.localeCompare(a.date))
    .slice(0, 4);

  return (
    <div className="flex flex-col gap-gutter-md">
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-sm">
        <header className="flex items-center justify-between gap-gutter-sm">
          <div className="flex items-center gap-gutter-xs">
            <span className="material-symbols-outlined text-title-md text-warning" aria-hidden="true">
              notifications_active
            </span>
            <h2 className="font-body text-title-lg text-light-on-surface">Ngân sách cần chú ý</h2>
          </div>
          <button
            type="button"
            onClick={() => onJumpTab('budgets')}
            className="text-label-md font-label text-light-primary hover:underline"
          >
            Xem chi tiết
          </button>
        </header>

        <div className="flex flex-col gap-gutter-sm">
          {priorityBudgets.map((c) => {
            const pct = c.budgetPct;
            const barColor =
              pct > 100 ? 'bg-light-error' : pct >= 80 ? 'bg-warning' : 'bg-success';
            return (
              <div key={c.id} className="flex flex-col gap-gutter-xs">
                <div className="flex items-center justify-between gap-gutter-sm">
                  <div className="flex items-center gap-gutter-xs min-w-0">
                    <span className="material-symbols-outlined text-body-md text-light-on-surface-variant" aria-hidden="true">
                      {c.icon}
                    </span>
                    <span className="font-body text-body-md text-light-on-surface truncate">{c.name}</span>
                  </div>
                  <span className="font-mono text-mono-sm text-light-on-surface-variant tabular-nums shrink-0">
                    {pct}% · {formatVND(c.amount)}
                  </span>
                </div>
                <div className="relative w-full h-1.5 rounded-full bg-light-surface-container overflow-hidden">
                  <div className={`h-full rounded-full ${barColor}`} style={{ width: `${Math.min(100, pct)}%` }} />
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-sm">
        <header className="flex items-center justify-between gap-gutter-sm">
          <div className="flex items-center gap-gutter-xs">
            <span className="material-symbols-outlined text-title-md text-light-primary" aria-hidden="true">
              receipt_long
            </span>
            <h2 className="font-body text-title-lg text-light-on-surface">Giao dịch gần đây</h2>
          </div>
          <button
            type="button"
            onClick={() => onJumpTab('ledger')}
            className="text-label-md font-label text-light-primary hover:underline"
          >
            Tất cả
          </button>
        </header>

        {recentTxs.length === 0 ? (
          <p className="font-body text-body-sm text-light-on-surface-variant py-gutter-sm">
            Chưa có giao dịch trong kỳ này.
          </p>
        ) : (
          <div className="divide-y divide-light-outline-variant/55 -mx-gutter-md">
            {recentTxs.map((tx) => {
              const cat = getCategoryMeta(tx.category, expenseCategories, incomeCategories);
              const isIncome = tx.type === 'income';
              return (
                <button
                  key={tx.id}
                  type="button"
                  onClick={() => onEditTx(tx)}
                  className="w-full px-gutter-md py-2.5 flex items-start gap-3 text-left hover:bg-light-surface-container-low/75 transition-colors"
                >
                  <span
                    className="w-9 h-9 rounded-md flex items-center justify-center shrink-0 mt-0.5"
                    style={{ backgroundColor: `${cat.hex}14` }}
                  >
                    <span
                      className="material-symbols-outlined text-[18px]"
                      style={{ color: cat.hex }}
                      aria-hidden="true"
                    >
                      {cat.icon}
                    </span>
                  </span>
                  <div className="min-w-0 flex-1 flex flex-col gap-0.5">
                    <div className="flex items-start justify-between gap-2">
                      <p className="font-body text-body-md text-light-on-surface font-semibold leading-snug break-words flex-1 min-w-0">
                        {tx.desc}
                      </p>
                      <span
                        className={`font-mono text-mono-md font-semibold tabular-nums whitespace-nowrap shrink-0 leading-snug ${
                          isIncome ? 'text-success' : 'text-light-on-surface'
                        }`}
                      >
                        {isIncome ? '+' : '-'}
                        {formatVND(tx.amount)}
                      </span>
                    </div>
                    <p className="font-body text-body-sm text-light-on-surface-variant">
                      <span className="font-mono text-mono-sm tabular-nums">{formatDateVN(tx.date)}</span>
                      <span aria-hidden="true"> · </span>
                      <span>{cat.name}</span>
                    </p>
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
};
