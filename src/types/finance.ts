export type TransactionType = 'income' | 'expense';

export type TrendMode = 'weekly' | 'monthly' | 'yearly';

export type SortMode = 'date-desc' | 'amount-desc' | 'amount-asc';

export type MobileTab = 'overview' | 'ledger' | 'budgets' | 'analytics';

export interface CategoryMeta {
  id: string;
  name: string;
  icon: string;
  colorClass: string;
  bgClass: string;
  hex: string;
  isCustom?: boolean;
}

export interface Transaction {
  id: string;
  type: TransactionType;
  category: string;
  amount: number;
  date: string; // YYYY-MM-DD
  desc: string;
  note?: string;
}

export type BudgetMap = Record<string, number>;

export interface PersistedState {
  transactions: Transaction[];
  budgets: BudgetMap;
  customExpenseCats: CategoryMeta[];
  customIncomeCats: CategoryMeta[];
}
