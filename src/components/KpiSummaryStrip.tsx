import React from 'react';
import { PeriodSummaryMetrics } from '../utils/analytics';
import { formatVND } from '../utils/format';

interface KpiSummaryStripProps {
  metrics: PeriodSummaryMetrics;
  variant: 'desktop' | 'mobile';
}

export const KpiSummaryStrip: React.FC<KpiSummaryStripProps> = ({ metrics, variant }) => {
  const barColor =
    metrics.budgetUsedPct > 100
      ? 'bg-light-error'
      : metrics.budgetUsedPct >= 80
      ? 'bg-warning'
      : 'bg-light-primary';

  const incomeDeltaText =
    metrics.incomeDeltaPct !== null
      ? `${metrics.incomeDeltaPct >= 0 ? '+' : ''}${metrics.incomeDeltaPct}% vs kỳ trước`
      : 'Kỳ mới';

  const expenseDeltaText =
    metrics.expenseDeltaPct !== null
      ? `${metrics.expenseDeltaPct >= 0 ? '+' : ''}${metrics.expenseDeltaPct}% vs kỳ trước`
      : 'Kỳ mới';

  const netPrefix = metrics.netBalance > 0 ? '+' : '';

  if (variant === 'mobile') {
    return (
      <section aria-label="Tổng quan tài chính" className="flex flex-col gap-gutter-sm">
        <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-sm">
          <header className="flex items-center justify-between gap-gutter-sm">
            <div className="flex items-center gap-gutter-xs">
              <span className="w-6 h-6 rounded bg-light-secondary-container text-light-on-secondary-container inline-flex items-center justify-center shrink-0">
                <span className="material-symbols-outlined text-body-md" aria-hidden="true">
                  account_balance
                </span>
              </span>
              <h2 className="font-label text-label-md text-light-on-surface-variant">Số dư ròng kỳ này</h2>
            </div>
            <span className="inline-flex items-center px-gutter-sm py-gutter-xs rounded-full bg-light-secondary-container text-light-on-secondary-container">
              <span className="font-label text-label-sm">Tiết kiệm {Math.max(0, metrics.savingsRate)}%</span>
            </span>
          </header>
          <p className="font-mono text-mono-lg text-light-primary tabular-nums">
            {netPrefix}
            {formatVND(metrics.netBalance)}
          </p>
          <div className="flex flex-col gap-gutter-xs">
            <div className="w-full h-1.5 rounded-full bg-light-surface-container overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-state-change ${barColor}`}
                style={{ width: `${Math.min(100, metrics.budgetUsedPct)}%` }}
              />
            </div>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Đã dùng {metrics.budgetUsedPct}% tổng ngân sách kỳ này
            </p>
          </div>
        </article>

        <div className="grid grid-cols-2 gap-gutter-sm items-stretch">
          <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col justify-between gap-gutter-xs h-full">
            <header className="flex items-center justify-between gap-gutter-xs">
              <h2 className="font-label text-label-md text-light-on-surface-variant">Thu nhập</h2>
              <span className="font-label text-label-sm text-on-success-container bg-success-container px-gutter-xs rounded">
                {metrics.incomeCount}
              </span>
            </header>
            <div className="flex flex-col gap-gutter-xs">
              <p className="font-mono text-mono-md text-success tabular-nums">{formatVND(metrics.totalIncome)}</p>
              <span className="font-mono text-mono-sm text-success tabular-nums">
                {metrics.incomeDeltaPct !== null ? `${metrics.incomeDeltaPct >= 0 ? '+' : ''}${metrics.incomeDeltaPct}%` : '—'}
              </span>
            </div>
          </article>

          <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col justify-between gap-gutter-xs h-full">
            <header className="flex items-center justify-between gap-gutter-xs">
              <h2 className="font-label text-label-md text-light-on-surface-variant">Chi tiêu</h2>
              <span className="font-label text-label-sm text-light-on-tertiary-container bg-light-tertiary-container px-gutter-xs rounded">
                {metrics.expenseCount}
              </span>
            </header>
            <div className="flex flex-col gap-gutter-xs">
              <p className="font-mono text-mono-md text-light-tertiary tabular-nums">{formatVND(metrics.totalExpense)}</p>
              <span className="font-mono text-mono-sm text-light-tertiary tabular-nums">
                {metrics.expenseDeltaPct !== null ? `${metrics.expenseDeltaPct >= 0 ? '+' : ''}${metrics.expenseDeltaPct}%` : '—'}
              </span>
            </div>
          </article>
        </div>
      </section>
    );
  }

  return (
    <section
      id="sec-overview"
      aria-label="Tổng quan tài chính"
      className="scroll-mt-24 grid grid-cols-1 md:grid-cols-3 gap-gutter-md items-stretch"
    >
      <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-sm h-full">
        <header className="flex items-center justify-between gap-gutter-sm">
          <div className="flex items-center gap-gutter-xs">
            <span className="w-7 h-7 rounded bg-success-container text-on-success-container inline-flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-title-md" aria-hidden="true">south_west</span>
            </span>
            <h2 className="font-label text-label-md text-light-on-surface-variant">Tổng thu nhập</h2>
          </div>
          <span className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full bg-success-container text-on-success-container">
            <span className="material-symbols-outlined text-body-sm" aria-hidden="true">trending_up</span>
            <span className="font-label text-label-sm">{metrics.incomeCount} khoản</span>
          </span>
        </header>
        <div className="flex flex-col gap-gutter-xs">
          <p className="font-mono text-mono-lg text-success tabular-nums">{formatVND(metrics.totalIncome)}</p>
          <div className="flex items-center justify-between gap-gutter-xs">
            <p className="font-body text-body-sm text-light-on-surface-variant">Thu nhập từ hợp đồng &amp; dự án</p>
            <span className="font-mono text-mono-sm text-success tabular-nums shrink-0">{incomeDeltaText}</span>
          </div>
        </div>
      </article>

      <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-sm h-full">
        <header className="flex items-center justify-between gap-gutter-sm">
          <div className="flex items-center gap-gutter-xs">
            <span className="w-7 h-7 rounded bg-light-tertiary-container text-light-on-tertiary-container inline-flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-title-md" aria-hidden="true">north_east</span>
            </span>
            <h2 className="font-label text-label-md text-light-on-surface-variant">Tổng chi tiêu</h2>
          </div>
          <span className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full bg-light-tertiary-container text-light-on-tertiary-container">
            <span className="material-symbols-outlined text-body-sm" aria-hidden="true">trending_down</span>
            <span className="font-label text-label-sm">{metrics.expenseCount} khoản</span>
          </span>
        </header>
        <div className="flex flex-col gap-gutter-xs">
          <p className="font-mono text-mono-lg text-light-tertiary tabular-nums">{formatVND(metrics.totalExpense)}</p>
          <div className="flex items-center justify-between gap-gutter-xs">
            <p className="font-body text-body-sm text-light-on-surface-variant">
              TB {formatVND(metrics.avgDailyExpense)}/ngày
            </p>
            <span className="font-mono text-mono-sm text-light-tertiary tabular-nums shrink-0">{expenseDeltaText}</span>
          </div>
        </div>
      </article>

      <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-sm h-full">
        <header className="flex items-center justify-between gap-gutter-sm">
          <div className="flex items-center gap-gutter-xs">
            <span className="w-7 h-7 rounded bg-light-secondary-container text-light-on-secondary-container inline-flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-title-md" aria-hidden="true">account_balance</span>
            </span>
            <h2 className="font-label text-label-md text-light-on-surface-variant">Số dư ròng kỳ này</h2>
          </div>
          <span className="inline-flex items-center px-gutter-sm py-gutter-xs rounded-full bg-light-secondary-container text-light-on-secondary-container">
            <span className="font-label text-label-sm">Tiết kiệm {Math.max(0, metrics.savingsRate)}%</span>
          </span>
        </header>
        <div className="flex flex-col gap-gutter-xs">
          <p className="font-mono text-mono-lg text-light-primary tabular-nums">
            {netPrefix}
            {formatVND(metrics.netBalance)}
          </p>
          <div className="flex flex-col gap-gutter-xs">
            <div className="w-full h-1.5 rounded-full bg-light-surface-container overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-state-change ${barColor}`}
                style={{ width: `${Math.min(100, metrics.budgetUsedPct)}%` }}
              />
            </div>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Đã dùng {metrics.budgetUsedPct}% tổng ngân sách kỳ này
            </p>
          </div>
        </div>
      </article>
    </section>
  );
};
