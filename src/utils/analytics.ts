import { BudgetMap, CategoryMeta, Transaction, TrendMode } from '../types/finance';

export function getCategoryMeta(
  id: string,
  expenseCategories: CategoryMeta[],
  incomeCategories: CategoryMeta[]
): CategoryMeta {
  return (
    expenseCategories.concat(incomeCategories).find((c) => c.id === id) || {
      id,
      name: 'Khác',
      icon: 'receipt',
      colorClass: 'text-light-on-surface-variant',
      bgClass: 'bg-light-outline',
      hex: '#747686',
    }
  );
}

export function getPeriodTransactions(transactions: Transaction[], period: string): Transaction[] {
  return transactions.filter((tx) => {
    if (period === 'Q4-2026') {
      return tx.date >= '2026-10-01' && tx.date <= '2026-12-31';
    }
    if (period.length === 10) {
      return tx.date === period;
    }
    return tx.date.startsWith(period);
  });
}

export function getPreviousPeriodTransactions(transactions: Transaction[], period: string): Transaction[] {
  if (period === 'Q4-2026') {
    return transactions.filter((tx) => tx.date >= '2026-07-01' && tx.date <= '2026-09-30');
  }
  if (period.length === 10) {
    const dt = new Date(period + 'T00:00:00');
    dt.setDate(dt.getDate() - 1);
    const prevIso = dt.toISOString().slice(0, 10);
    return transactions.filter((tx) => tx.date === prevIso);
  }
  const parts = period.split('-').map(Number);
  if (parts.length === 2 && !Number.isNaN(parts[0]) && !Number.isNaN(parts[1])) {
    let year = parts[0];
    let month = parts[1] - 1;
    if (month < 1) {
      month = 12;
      year -= 1;
    }
    const prevYm = `${year}-${String(month).padStart(2, '0')}`;
    return transactions.filter((tx) => tx.date.startsWith(prevYm));
  }
  return [];
}

export interface PeriodSummaryMetrics {
  totalIncome: number;
  totalExpense: number;
  incomeCount: number;
  expenseCount: number;
  netBalance: number;
  savingsRate: number;
  avgDailyExpense: number;
  incomeDeltaPct: number | null;
  expenseDeltaPct: number | null;
  totalBudget: number;
  budgetUsedPct: number;
}

export function computePeriodMetrics(
  transactions: Transaction[],
  period: string,
  budgets: BudgetMap,
  expenseCategories: CategoryMeta[]
): PeriodSummaryMetrics {
  const periodTxs = getPeriodTransactions(transactions, period);
  const incomes = periodTxs.filter((t) => t.type === 'income');
  const expenses = periodTxs.filter((t) => t.type === 'expense');

  const totalIncome = incomes.reduce((s, t) => s + t.amount, 0);
  const totalExpense = expenses.reduce((s, t) => s + t.amount, 0);
  const netBalance = totalIncome - totalExpense;
  const savingsRate = totalIncome > 0 ? Math.round((netBalance / totalIncome) * 100) : 0;

  const prevTxs = getPreviousPeriodTransactions(transactions, period);
  const prevIncome = prevTxs.filter((t) => t.type === 'income').reduce((s, t) => s + t.amount, 0);
  const prevExpense = prevTxs.filter((t) => t.type === 'expense').reduce((s, t) => s + t.amount, 0);

  const incomeDeltaPct = prevIncome > 0 ? Math.round(((totalIncome - prevIncome) / prevIncome) * 100) : null;
  const expenseDeltaPct = prevExpense > 0 ? Math.round(((totalExpense - prevExpense) / prevExpense) * 100) : null;

  const daysInPeriod = period.length === 10 ? 1 : period === 'Q4-2026' ? 92 : period === '2026-12' ? 13 : 30;
  const avgDailyExpense = Math.round(totalExpense / Math.max(1, daysInPeriod));

  const multiplier = period === 'Q4-2026' ? 3 : 1;
  const totalBudget = expenseCategories.reduce((sum, c) => sum + (budgets[c.id] || 1000000) * multiplier, 0);
  const budgetUsedPct = totalBudget > 0 ? Math.round((totalExpense / totalBudget) * 100) : 0;

  return {
    totalIncome,
    totalExpense,
    incomeCount: incomes.length,
    expenseCount: expenses.length,
    netBalance,
    savingsRate,
    avgDailyExpense,
    incomeDeltaPct,
    expenseDeltaPct,
    totalBudget,
    budgetUsedPct,
  };
}

export interface CategoryBreakdownItem extends CategoryMeta {
  amount: number;
  count: number;
  pct: number;
  limit: number;
  budgetPct: number;
}

export function computeCategoryBreakdown(
  periodTxs: Transaction[],
  period: string,
  budgets: BudgetMap,
  expenseCategories: CategoryMeta[]
): CategoryBreakdownItem[] {
  const expenses = periodTxs.filter((t) => t.type === 'expense');
  const totalExpense = expenses.reduce((s, t) => s + t.amount, 0);
  const multiplier = period === 'Q4-2026' ? 3 : 1;

  return expenseCategories
    .map((c) => {
      const catExpenses = expenses.filter((t) => t.category === c.id);
      const amount = catExpenses.reduce((s, t) => s + t.amount, 0);
      const count = catExpenses.length;
      const pct = totalExpense > 0 ? Math.round((amount / totalExpense) * 100) : 0;
      const limit = (budgets[c.id] || 1000000) * multiplier;
      const budgetPct = limit > 0 ? Math.round((amount / limit) * 100) : 0;
      return { ...c, amount, count, pct, limit, budgetPct };
    })
    .sort((a, b) => b.amount - a.amount);
}

export interface TrendBucket {
  label: string;
  fullLabel: string;
  income: number;
  expense: number;
}

export function computeTrendBuckets(
  transactions: Transaction[],
  period: string,
  mode: TrendMode
): { subtitle: string; buckets: TrendBucket[] } {
  if (mode === 'weekly') {
    const weekDates = [
      { date: '2026-12-07', label: 'T2 (07/12)' },
      { date: '2026-12-08', label: 'T3 (08/12)' },
      { date: '2026-12-09', label: 'T4 (09/12)' },
      { date: '2026-12-10', label: 'T5 (10/12)' },
      { date: '2026-12-11', label: 'T6 (11/12)' },
      { date: '2026-12-12', label: 'T7 (12/12)' },
      { date: '2026-12-13', label: 'CN (13/12)' },
    ];
    return {
      subtitle: 'Biến động chi tiêu & thu nhập trong tuần (07/12 – 13/12/2026)',
      buckets: weekDates.map((wd) => {
        const dTxs = transactions.filter((t) => t.date === wd.date);
        return {
          label: wd.label.split(' ')[0],
          fullLabel: wd.label,
          income: dTxs.filter((t) => t.type === 'income').reduce((s, t) => s + t.amount, 0),
          expense: dTxs.filter((t) => t.type === 'expense').reduce((s, t) => s + t.amount, 0),
        };
      }),
    };
  }

  if (mode === 'monthly') {
    const targetMonth = period === 'Q4-2026' ? '2026-12' : period.slice(0, 7);
    const monthTxs = transactions.filter((tx) => tx.date.startsWith(targetMonth));
    const [yearStr, monthStr] = targetMonth.split('-');
    const weeks = [
      { label: 'Tuần 1', fullLabel: `Tuần 1 (01–07/${monthStr})`, min: 1, max: 7, income: 0, expense: 0 },
      { label: 'Tuần 2', fullLabel: `Tuần 2 (08–14/${monthStr})`, min: 8, max: 14, income: 0, expense: 0 },
      { label: 'Tuần 3', fullLabel: `Tuần 3 (15–21/${monthStr})`, min: 15, max: 21, income: 0, expense: 0 },
      { label: 'Tuần 4', fullLabel: `Tuần 4 (22–31/${monthStr})`, min: 22, max: 31, income: 0, expense: 0 },
    ];
    monthTxs.forEach((tx) => {
      const day = Number(tx.date.slice(8, 10));
      const week = weeks.find((wk) => day >= wk.min && day <= wk.max);
      if (!week) return;
      if (tx.type === 'income') week.income += tx.amount;
      else week.expense += tx.amount;
    });
    return {
      subtitle: `Biến động chi tiêu & thu nhập trong Tháng ${Number(monthStr)}/${yearStr}`,
      buckets: weeks.map(({ label, fullLabel, income, expense }) => ({ label, fullLabel, income, expense })),
    };
  }

  const targetYear = period === 'Q4-2026' ? '2026' : period.slice(0, 4);
  const months = [`${targetYear}-07`, `${targetYear}-08`, `${targetYear}-09`, `${targetYear}-10`, `${targetYear}-11`, `${targetYear}-12`];
  return {
    subtitle: `Biến động chi tiêu & thu nhập trong năm ${targetYear} (Tháng 07 – 12)`,
    buckets: months.map((m) => {
      const mTxs = transactions.filter((t) => t.date.startsWith(m));
      return {
        label: `T${m.slice(5, 7)}`,
        fullLabel: `Tháng ${m.slice(5, 7)}/${targetYear}`,
        income: mTxs.filter((t) => t.type === 'income').reduce((s, t) => s + t.amount, 0),
        expense: mTxs.filter((t) => t.type === 'expense').reduce((s, t) => s + t.amount, 0),
      };
    }),
  };
}
