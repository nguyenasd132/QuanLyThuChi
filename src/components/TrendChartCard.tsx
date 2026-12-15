import React, { useMemo, useState } from 'react';
import { Transaction, TrendMode } from '../types/finance';
import { computeTrendBuckets } from '../utils/analytics';
import { formatShortVND, formatVND } from '../utils/format';

interface TrendChartCardProps {
  transactions: Transaction[];
  period: string;
  trendMode: TrendMode;
  onChangeTrendMode: (mode: TrendMode) => void;
}

export const TrendChartCard: React.FC<TrendChartCardProps> = ({
  transactions,
  period,
  trendMode,
  onChangeTrendMode,
}) => {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  const { subtitle, buckets } = useMemo(
    () => computeTrendBuckets(transactions, period, trendMode),
    [transactions, period, trendMode]
  );

  const avgInc = useMemo(
    () => (buckets.length ? Math.round(buckets.reduce((s, b) => s + b.income, 0) / buckets.length) : 0),
    [buckets]
  );
  const avgExp = useMemo(
    () => (buckets.length ? Math.round(buckets.reduce((s, b) => s + b.expense, 0) / buckets.length) : 0),
    [buckets]
  );
  const peakExp = useMemo(
    () => (buckets.length ? Math.max(...buckets.map((b) => b.expense)) : 0),
    [buckets]
  );

  const maxVal = useMemo(
    () => Math.max(1_000_000, ...buckets.map((b) => Math.max(b.income, b.expense))),
    [buckets]
  );

  const width = 620;
  const height = 215;
  const padLeft = 48;
  const padBottom = 28;
  const padTop = 14;
  const plotW = width - padLeft - 12;
  const plotH = height - padBottom - padTop;
  const groupW = buckets.length > 0 ? plotW / buckets.length : plotW;
  const barW = Math.min(20, Math.max(8, groupW * 0.32));

  const activeBucket = hoveredIdx !== null && buckets[hoveredIdx] ? buckets[hoveredIdx] : null;
  const readoutText = activeBucket
    ? `${activeBucket.fullLabel} · Thu ${formatVND(activeBucket.income)} · Chi ${formatVND(activeBucket.expense)}`
    : 'Di chuột hoặc chạm vào cột để xem chi tiết';

  return (
    <section
      id="sec-trend"
      className="scroll-mt-24 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md lg:p-gutter-lg flex flex-col gap-gutter-sm lg:gap-gutter-md"
    >
      <header className="flex flex-col lg:flex-row lg:flex-wrap lg:items-center lg:justify-between gap-gutter-sm">
        <div>
          <h2 className="font-body text-title-lg lg:text-headline-sm text-light-on-surface">
            Xu hướng thu chi
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">{subtitle}</p>
        </div>
        <div
          className="grid grid-cols-3 lg:inline-flex rounded border border-light-outline-variant bg-light-surface-container-low p-gutter-xs gap-gutter-xs"
          role="tablist"
          aria-label="Chế độ xem xu hướng"
        >
          {(
            [
              { id: 'weekly', label: 'Trong tuần' },
              { id: 'monthly', label: 'Trong tháng' },
              { id: 'yearly', label: 'Trong năm' },
            ] as const
          ).map((tab) => {
            const active = trendMode === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => {
                  setHoveredIdx(null);
                  onChangeTrendMode(tab.id);
                }}
                className={`px-gutter-xs lg:px-gutter-sm py-gutter-xs rounded-sm text-label-sm lg:text-label-md font-label border transition-colors duration-state-change whitespace-nowrap ${
                  active
                    ? 'bg-light-surface-container-lowest text-light-primary border-light-outline-variant'
                    : 'text-light-on-surface-variant hover:text-light-on-surface border-transparent'
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
      </header>

      <div className="grid grid-cols-3 gap-gutter-xs lg:gap-gutter-sm bg-light-surface-container-low border border-light-outline-variant rounded p-gutter-sm">
        <div className="flex flex-col min-w-0">
          <span className="font-label text-label-sm text-light-on-surface-variant truncate">Thu trung bình/kỳ</span>
          <span className="font-mono text-mono-sm text-success tabular-nums truncate">{formatVND(avgInc)}</span>
        </div>
        <div className="flex flex-col border-l border-light-outline-variant pl-gutter-xs lg:pl-gutter-sm min-w-0">
          <span className="font-label text-label-sm text-light-on-surface-variant truncate">Chi trung bình/kỳ</span>
          <span className="font-mono text-mono-sm text-light-primary tabular-nums truncate">{formatVND(avgExp)}</span>
        </div>
        <div className="flex flex-col border-l border-light-outline-variant pl-gutter-xs lg:pl-gutter-sm min-w-0">
          <span className="font-label text-label-sm text-light-on-surface-variant truncate">Đỉnh chi tiêu</span>
          <span className="font-mono text-mono-sm text-light-tertiary tabular-nums truncate">{formatVND(peakExp)}</span>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-gutter-sm">
        <div className="flex items-center gap-gutter-sm lg:gap-gutter-md">
          <span className="inline-flex items-center gap-gutter-xs">
            <span className="w-3 h-3 rounded-sm bg-light-primary inline-block" />
            <span className="font-body text-body-sm text-light-on-surface-variant">Chi tiêu</span>
          </span>
          <span className="inline-flex items-center gap-gutter-xs">
            <span className="w-3 h-3 rounded-sm bg-success inline-block" />
            <span className="font-body text-body-sm text-light-on-surface-variant">Thu nhập</span>
          </span>
          <span className="inline-flex items-center gap-gutter-xs">
            <span className="w-4 border-t-2 border-dashed border-warning inline-block" />
            <span className="font-body text-body-sm text-light-on-surface-variant">TB chi</span>
          </span>
        </div>
        <span className="px-gutter-sm py-gutter-xs rounded bg-light-surface-container-low border border-light-outline-variant font-mono text-mono-sm text-light-on-surface-variant tabular-nums truncate max-w-full">
          {readoutText}
        </span>
      </div>

      <div className="w-full overflow-x-auto">
        {buckets.length === 0 ? (
          <div className="py-gutter-xl text-center text-body-sm text-light-on-surface-variant">
            Chưa có dữ liệu biểu đồ cho kỳ này.
          </div>
        ) : (
          <div className="min-w-[460px] lg:min-w-[520px] w-full">
            <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-52 overflow-visible" role="img" aria-label="Biểu đồ xu hướng thu chi">
              {[0, 1, 2, 3, 4].map((i) => {
                const y = padTop + plotH - (plotH * i) / 4;
                const val = (maxVal * i) / 4;
                return (
                  <g key={`grid-${i}`}>
                    <line
                      x1={padLeft}
                      y1={y}
                      x2={width - 8}
                      y2={y}
                      stroke="#C4C5D7"
                      strokeDasharray="3 3"
                      strokeWidth="1"
                    />
                    <text
                      x={padLeft - 6}
                      y={y + 4}
                      textAnchor="end"
                      fill="#434655"
                      fontFamily="JetBrains Mono, monospace"
                      fontSize="10"
                    >
                      {formatShortVND(val)}
                    </text>
                  </g>
                );
              })}

              {avgExp > 0 && (
                <line
                  x1={padLeft}
                  y1={padTop + plotH - (avgExp / maxVal) * plotH}
                  x2={width - 8}
                  y2={padTop + plotH - (avgExp / maxVal) * plotH}
                  stroke="#B45309"
                  strokeDasharray="5 3"
                  strokeWidth="1.5"
                />
              )}

              {buckets.map((b, idx) => {
                const cx = padLeft + idx * groupW + groupW / 2;
                const expH = (b.expense / maxVal) * plotH;
                const incH = (b.income / maxVal) * plotH;
                const expY = padTop + plotH - expH;
                const incY = padTop + plotH - incH;
                const isHovered = hoveredIdx === idx;

                return (
                  <g
                    key={b.label}
                    className="cursor-pointer"
                    onMouseEnter={() => setHoveredIdx(idx)}
                    onMouseLeave={() => setHoveredIdx(null)}
                    onClick={() => setHoveredIdx(idx)}
                  >
                    <rect
                      x={cx - barW - 6}
                      y={padTop}
                      width={barW * 2 + 12}
                      height={plotH}
                      rx="4"
                      fill={isHovered ? '#F0F3F9' : 'transparent'}
                    />
                    <rect
                      x={cx - barW - 2}
                      y={expY}
                      width={barW}
                      height={Math.max(2, expH)}
                      rx="3"
                      fill="#0037B0"
                      opacity={isHovered ? 1 : 0.9}
                    />
                    <rect
                      x={cx + 2}
                      y={incY}
                      width={barW}
                      height={Math.max(2, incH)}
                      rx="3"
                      fill="#15803D"
                      opacity={isHovered ? 1 : 0.9}
                    />
                    <text
                      x={cx}
                      y={height - 8}
                      textAnchor="middle"
                      fill={isHovered ? '#0037B0' : '#434655'}
                      fontWeight={isHovered ? '600' : '400'}
                      fontFamily="JetBrains Mono, monospace"
                      fontSize="10"
                    >
                      {b.label}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        )}
      </div>
    </section>
  );
};
