import React, { useMemo } from 'react';
import { CategoryMeta, SortMode, Transaction, TransactionType } from '../types/finance';
import { getCategoryMeta } from '../utils/analytics';
import { formatDateGroupLabel, formatDateVN, formatVND } from '../utils/format';

interface TransactionLedgerCardProps {
  periodTxs: Transaction[];
  expenseCategories: CategoryMeta[];
  incomeCategories: CategoryMeta[];
  search: string;
  typeFilter: 'all' | TransactionType;
  categoryFilter: string;
  sortBy: SortMode;
  onChangeSearch: (value: string) => void;
  onChangeTypeFilter: (type: 'all' | TransactionType) => void;
  onChangeCategoryFilter: (catId: string) => void;
  onChangeSortBy: (sort: SortMode) => void;
  onResetFilters: () => void;
  onOpenAdd: () => void;
  onEditTx: (tx: Transaction) => void;
  onDeleteTx: (id: string) => void;
}

interface DateGroup {
  date: string;
  label: string;
  net: number;
  items: Transaction[];
}

export const TransactionLedgerCard: React.FC<TransactionLedgerCardProps> = ({
  periodTxs,
  expenseCategories,
  incomeCategories,
  search,
  typeFilter,
  categoryFilter,
  sortBy,
  onChangeSearch,
  onChangeTypeFilter,
  onChangeCategoryFilter,
  onChangeSortBy,
  onResetFilters,
  onOpenAdd,
  onEditTx,
  onDeleteTx,
}) => {
  const allCategories = useMemo(
    () => expenseCategories.concat(incomeCategories),
    [expenseCategories, incomeCategories]
  );

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return periodTxs
      .filter((tx) => {
        if (typeFilter !== 'all' && tx.type !== typeFilter) return false;
        if (categoryFilter !== 'all' && tx.category !== categoryFilter) return false;
        if (q && !tx.desc.toLowerCase().includes(q) && !(tx.note || '').toLowerCase().includes(q)) {
          return false;
        }
        return true;
      })
      .sort((a, b) => {
        if (sortBy === 'amount-desc') return b.amount - a.amount;
        if (sortBy === 'amount-asc') return a.amount - b.amount;
        return b.date.localeCompare(a.date);
      });
  }, [periodTxs, search, typeFilter, categoryFilter, sortBy]);

  const groupedByDate = useMemo<DateGroup[]>(() => {
    if (sortBy !== 'date-desc') return [];
    const map = new Map<string, Transaction[]>();
    filtered.forEach((tx) => {
      const existing = map.get(tx.date);
      if (existing) existing.push(tx);
      else map.set(tx.date, [tx]);
    });
    return Array.from(map.entries()).map(([date, items]) => {
      const net = items.reduce((acc, t) => acc + (t.type === 'income' ? t.amount : -t.amount), 0);
      return {
        date,
        label: formatDateGroupLabel(date),
        net,
        items,
      };
    });
  }, [filtered, sortBy]);

  const filteredIncome = useMemo(
    () => filtered.filter((t) => t.type === 'income').reduce((s, t) => s + t.amount, 0),
    [filtered]
  );
  const filteredExpense = useMemo(
    () => filtered.filter((t) => t.type === 'expense').reduce((s, t) => s + t.amount, 0),
    [filtered]
  );
  const filteredNet = filteredIncome - filteredExpense;

  const hasActiveFilter = search.trim() !== '' || typeFilter !== 'all' || categoryFilter !== 'all';

  const renderTransactionRow = (tx: Transaction, showInlineDate: boolean) => {
    const cat = getCategoryMeta(tx.category, expenseCategories, incomeCategories);
    const isIncome = tx.type === 'income';
    const iconTintBg = `${cat.hex}14`;

    return (
      <div
        key={tx.id}
        onClick={() => onEditTx(tx)}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            onEditTx(tx);
          }
        }}
        className="group px-gutter-md py-3 flex items-start gap-3 hover:bg-light-surface-container-low/75 focus-visible:bg-light-surface-container-low focus-visible:outline-none transition-colors duration-state-change cursor-pointer"
      >
        <div
          className="w-9 h-9 rounded-md flex items-center justify-center shrink-0 mt-0.5"
          style={{ backgroundColor: iconTintBg }}
        >
          <span
            className="material-symbols-outlined text-[18px]"
            style={{ color: cat.hex }}
            aria-hidden="true"
          >
            {cat.icon}
          </span>
        </div>

        <div className="min-w-0 flex-1 flex flex-col gap-1">
          {/* Line 1: Full Activity Name + Amount */}
          <div className="flex items-start justify-between gap-2.5">
            <p className="font-body text-body-md font-semibold text-light-on-surface leading-snug break-words flex-1 min-w-0">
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

          {/* Line 2: Category & Note metadata + Actions */}
          <div className="flex items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-body-sm text-light-on-surface-variant min-w-0">
              {showInlineDate && (
                <>
                  <span className="font-mono text-mono-sm tabular-nums shrink-0">{formatDateVN(tx.date)}</span>
                  <span aria-hidden="true">·</span>
                </>
              )}
              <span>{cat.name}</span>
              {tx.note && (
                <>
                  <span aria-hidden="true">·</span>
                  <span className="text-light-outline">{tx.note}</span>
                </>
              )}
            </div>

            <div
              className="flex items-center gap-0.5 shrink-0 sm:opacity-0 sm:group-hover:opacity-100 sm:group-focus-within:opacity-100 transition-opacity duration-state-change"
              onClick={(e) => e.stopPropagation()}
            >
              <button
                type="button"
                aria-label={`Sửa ${tx.desc}`}
                title="Chỉnh sửa"
                onClick={() => onEditTx(tx)}
                className="w-6 h-6 rounded text-light-on-surface-variant hover:text-light-primary hover:bg-light-surface-container inline-flex items-center justify-center transition-colors"
              >
                <span className="material-symbols-outlined text-[15px]" aria-hidden="true">edit</span>
              </button>
              <button
                type="button"
                aria-label={`Xóa ${tx.desc}`}
                title="Xóa giao dịch"
                onClick={() => onDeleteTx(tx.id)}
                className="w-6 h-6 rounded text-light-on-surface-variant hover:text-light-error hover:bg-light-error-container/50 inline-flex items-center justify-center transition-colors"
              >
                <span className="material-symbols-outlined text-[15px]" aria-hidden="true">delete</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  };

  return (
    <section
      id="sec-ledger"
      className="scroll-mt-24 bg-light-surface-container-lowest border border-light-outline-variant rounded-md overflow-hidden flex flex-col"
    >
      {/* Top Header */}
      <header className="px-gutter-md lg:px-gutter-lg pt-gutter-md lg:pt-gutter-lg pb-gutter-sm flex items-center justify-between gap-gutter-sm">
        <div>
          <h2 className="font-body text-title-lg lg:text-headline-sm text-light-on-surface">
            Lịch sử chi tiêu
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant mt-0.5">
            {filtered.length} giao dịch{hasActiveFilter ? ' khớp bộ lọc' : ' trong kỳ'}
          </p>
        </div>
        <div className="flex items-center gap-gutter-xs shrink-0">
          {hasActiveFilter && (
            <button
              type="button"
              onClick={onResetFilters}
              className="px-gutter-sm py-gutter-xs rounded text-label-sm font-label text-light-on-surface-variant hover:text-light-primary hover:bg-light-surface-container-low transition-colors whitespace-nowrap"
            >
              Xóa lọc
            </button>
          )}
          <button
            type="button"
            onClick={onOpenAdd}
            className="inline-flex items-center gap-gutter-xs px-gutter-sm py-1.5 rounded bg-light-surface-container-low border border-light-outline-variant text-label-md font-label text-light-primary hover:bg-light-surface-container transition-colors duration-state-change whitespace-nowrap"
          >
            <span className="material-symbols-outlined text-[16px]" aria-hidden="true">add</span>
            <span className="hidden sm:inline">Ghi nhận mới</span>
            <span className="sm:hidden">Ghi mới</span>
          </button>
        </div>
      </header>

      {/* Search & Filters Toolbar */}
      <div className="px-gutter-md lg:px-gutter-lg pb-gutter-md flex flex-col gap-2.5 border-b border-light-outline-variant">
        <div className="relative flex items-center">
          <span
            aria-hidden="true"
            className="material-symbols-outlined text-[18px] text-light-on-surface-variant absolute left-3 pointer-events-none"
          >
            search
          </span>
          <label htmlFor="ledger-search-input" className="sr-only">Tìm kiếm giao dịch</label>
          <input
            id="ledger-search-input"
            type="text"
            value={search}
            onChange={(e) => onChangeSearch(e.target.value)}
            placeholder="Tìm theo mô tả, ghi chú hoặc dự án..."
            className="w-full pl-9 pr-8 py-2 rounded bg-light-surface-container-low/70 border border-light-outline-variant text-body-md font-body text-light-on-surface placeholder:text-light-on-surface-variant focus:bg-light-surface-container-lowest focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none transition-colors"
          />
          {search && (
            <button
              type="button"
              aria-label="Xóa từ khóa tìm kiếm"
              onClick={() => onChangeSearch('')}
              className="absolute right-2 w-6 h-6 rounded-full text-light-on-surface-variant hover:text-light-on-surface hover:bg-light-surface-container inline-flex items-center justify-center"
            >
              <span className="material-symbols-outlined text-[15px]" aria-hidden="true">close</span>
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          {/* Segmented Type Filter */}
          <div
            className="inline-flex items-center p-0.5 rounded bg-light-surface-container-low border border-light-outline-variant"
            role="group"
            aria-label="Lọc loại giao dịch"
          >
            {(
              [
                { id: 'all', label: 'Tất cả' },
                { id: 'expense', label: 'Chi tiêu' },
                { id: 'income', label: 'Thu nhập' },
              ] as const
            ).map((item) => {
              const active = typeFilter === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onChangeTypeFilter(item.id)}
                  className={`px-2.5 py-1 rounded-sm text-label-sm font-label transition-colors whitespace-nowrap ${
                    active
                      ? 'bg-light-surface-container-lowest text-light-primary shadow-xs'
                      : 'text-light-on-surface-variant hover:text-light-on-surface'
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </div>

          <div className="flex items-center gap-1.5">
            <label htmlFor="category-filter-select" className="sr-only">Lọc theo danh mục</label>
            <select
              id="category-filter-select"
              value={categoryFilter}
              onChange={(e) => onChangeCategoryFilter(e.target.value)}
              className="rounded bg-light-surface-container-lowest border border-light-outline-variant text-label-sm font-label text-light-on-surface py-1.5 pl-2.5 pr-7 max-w-[148px] truncate focus:border-light-primary focus:ring-1 focus:ring-light-primary"
            >
              <option value="all">Mọi danh mục</option>
              {allCategories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>

            <label htmlFor="sort-select" className="sr-only">Sắp xếp giao dịch</label>
            <select
              id="sort-select"
              value={sortBy}
              onChange={(e) => onChangeSortBy(e.target.value as SortMode)}
              className="rounded bg-light-surface-container-lowest border border-light-outline-variant text-label-sm font-label text-light-on-surface py-1.5 pl-2.5 pr-7 focus:border-light-primary focus:ring-1 focus:ring-light-primary"
            >
              <option value="date-desc">Mới nhất</option>
              <option value="amount-desc">Lớn nhất</option>
              <option value="amount-asc">Nhỏ nhất</option>
            </select>
          </div>
        </div>
      </div>

      {/* Clean 3-Column Filtered Summary Bar */}
      <div className="grid grid-cols-3 divide-x divide-light-outline-variant bg-light-surface-container-low/60 border-b border-light-outline-variant">
        <div className="px-3 py-2 flex flex-col min-w-0">
          <span className="font-label text-label-sm text-light-on-surface-variant truncate">Tổng thu</span>
          <span className="font-mono text-mono-sm font-semibold text-success tabular-nums truncate">
            +{formatVND(filteredIncome)}
          </span>
        </div>
        <div className="px-3 py-2 flex flex-col min-w-0">
          <span className="font-label text-label-sm text-light-on-surface-variant truncate">Tổng chi</span>
          <span className="font-mono text-mono-sm font-semibold text-light-tertiary tabular-nums truncate">
            -{formatVND(filteredExpense)}
          </span>
        </div>
        <div className="px-3 py-2 flex flex-col min-w-0">
          <span className="font-label text-label-sm text-light-on-surface-variant truncate">Chênh lệch</span>
          <span
            className={`font-mono text-mono-sm font-semibold tabular-nums truncate ${
              filteredNet >= 0 ? 'text-light-primary' : 'text-light-error'
            }`}
          >
            {filteredNet > 0 ? '+' : ''}
            {formatVND(filteredNet)}
          </span>
        </div>
      </div>

      {/* Transaction Feed */}
      {filtered.length === 0 ? (
        <div className="px-gutter-lg py-10 text-center flex flex-col items-center gap-gutter-sm">
          <div className="w-11 h-11 rounded-full bg-light-surface-container flex items-center justify-center text-light-on-surface-variant">
            <span className="material-symbols-outlined text-headline-md" aria-hidden="true">
              receipt_long
            </span>
          </div>
          <div className="flex flex-col gap-0.5">
            <p className="font-title text-title-md text-light-on-surface">Chưa có giao dịch phù hợp</p>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Thử thay đổi bộ lọc hoặc ghi nhận khoản thu chi mới.
            </p>
          </div>
          <div className="flex items-center gap-gutter-xs mt-1">
            {hasActiveFilter && (
              <button
                type="button"
                onClick={onResetFilters}
                className="px-gutter-md py-1.5 rounded border border-light-outline-variant text-label-md font-label text-light-on-surface hover:bg-light-surface-container-low"
              >
                Đặt lại bộ lọc
              </button>
            )}
            <button
              type="button"
              onClick={onOpenAdd}
              className="px-gutter-md py-1.5 rounded bg-light-primary text-light-on-primary text-label-md font-label hover:bg-light-primary-container"
            >
              Thêm giao dịch
            </button>
          </div>
        </div>
      ) : sortBy === 'date-desc' ? (
        <div className="max-h-[700px] overflow-y-auto divide-y divide-light-outline-variant/60">
          {groupedByDate.map((group) => (
            <div key={group.date}>
              <div className="sticky top-0 z-10 px-gutter-md py-1.5 bg-light-surface-container-low/95 backdrop-blur-xs border-b border-light-outline-variant/60 flex items-center justify-between gap-2">
                <span className="font-label text-label-sm text-light-on-surface-variant">
                  {group.label}
                </span>
                <span
                  className={`font-mono text-mono-sm tabular-nums ${
                    group.net >= 0 ? 'text-success' : 'text-light-on-surface-variant'
                  }`}
                >
                  {group.net > 0 ? '+' : ''}
                  {formatVND(group.net)}
                </span>
              </div>
              <div className="divide-y divide-light-outline-variant/45">
                {group.items.map((tx) => renderTransactionRow(tx, false))}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="max-h-[700px] overflow-y-auto divide-y divide-light-outline-variant/55">
          {filtered.map((tx) => renderTransactionRow(tx, true))}
        </div>
      )}
    </section>
  );
};
