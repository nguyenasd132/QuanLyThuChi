import { useEffect, useMemo, useState } from 'react';
import { AiAssistantCard } from './components/AiAssistantCard';
import { BudgetTrackerCard } from './components/BudgetTrackerCard';
import { CategoryModal } from './components/CategoryModal';
import { Header } from './components/Header';
import { KpiSummaryStrip } from './components/KpiSummaryStrip';
import { MobileBottomNav } from './components/MobileBottomNav';
import { MobileOverviewPreviews } from './components/MobileOverviewPreviews';
import { SpendingStructureCard } from './components/SpendingStructureCard';
import { TransactionDrawer } from './components/TransactionDrawer';
import { TransactionLedgerCard } from './components/TransactionLedgerCard';
import { TrendChartCard } from './components/TrendChartCard';
import { loadPersistedState, savePersistedState } from './data/defaults';
import {
  BudgetMap,
  CategoryMeta,
  MobileTab,
  SortMode,
  Transaction,
  TransactionType,
  TrendMode,
} from './types/finance';
import {
  computeCategoryBreakdown,
  computePeriodMetrics,
  getPeriodTransactions,
} from './utils/analytics';

export default function App() {
  const initialData = useMemo(() => loadPersistedState(), []);

  const [transactions, setTransactions] = useState<Transaction[]>(initialData.transactions);
  const [budgets, setBudgets] = useState<BudgetMap>(initialData.budgets);
  const [expenseCategories, setExpenseCategories] = useState<CategoryMeta[]>(initialData.expenseCategories);
  const [incomeCategories, setIncomeCategories] = useState<CategoryMeta[]>(initialData.incomeCategories);

  const [period, setPeriod] = useState<string>('2026-12');
  const [trendMode, setTrendMode] = useState<TrendMode>('weekly');
  const [search, setSearch] = useState<string>('');
  const [typeFilter, setTypeFilter] = useState<'all' | TransactionType>('all');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [sortBy, setSortBy] = useState<SortMode>('date-desc');

  const [activeDesktopSection, setActiveDesktopSection] = useState<string>('sec-overview');
  const [mobileTab, setMobileTab] = useState<MobileTab>('overview');

  const [drawerOpen, setDrawerOpen] = useState<boolean>(false);
  const [editingTx, setEditingTx] = useState<Transaction | null>(null);
  const [forcedCategory, setForcedCategory] = useState<{ id: string; type: TransactionType } | null>(null);

  const [catModalOpen, setCatModalOpen] = useState<boolean>(false);
  const [catModalDefaultType, setCatModalDefaultType] = useState<TransactionType>('expense');

  useEffect(() => {
    savePersistedState(transactions, budgets, expenseCategories, incomeCategories);
  }, [transactions, budgets, expenseCategories, incomeCategories]);

  const periodTxs = useMemo(
    () => getPeriodTransactions(transactions, period),
    [transactions, period]
  );

  const metrics = useMemo(
    () => computePeriodMetrics(transactions, period, budgets, expenseCategories),
    [transactions, period, budgets, expenseCategories]
  );

  const categoryBreakdown = useMemo(
    () => computeCategoryBreakdown(periodTxs, period, budgets, expenseCategories),
    [periodTxs, period, budgets, expenseCategories]
  );

  const defaultDrawerDate = useMemo(() => {
    if (period.length === 10) return period;
    if (period === 'Q4-2026') return '2026-12-13';
    return `${period}-13`;
  }, [period]);

  const handleOpenAddDrawer = () => {
    setEditingTx(null);
    setForcedCategory(null);
    setDrawerOpen(true);
  };

  const handleOpenEditDrawer = (tx: Transaction) => {
    setEditingTx(tx);
    setForcedCategory(null);
    setDrawerOpen(true);
  };

  const handleSaveTransaction = (data: Omit<Transaction, 'id'>, existingId?: string) => {
    if (existingId) {
      setTransactions((prev) => prev.map((t) => (t.id === existingId ? { id: existingId, ...data } : t)));
    } else {
      const newTx: Transaction = {
        id: `tx_${Date.now()}`,
        ...data,
      };
      setTransactions((prev) => [newTx, ...prev]);
    }
  };

  const handleDeleteTransaction = (id: string) => {
    setTransactions((prev) => prev.filter((t) => t.id !== id));
  };

  const handleUpdateBudget = (catId: string, newLimit: number) => {
    setBudgets((prev) => ({ ...prev, [catId]: newLimit }));
  };

  const handleSaveCategory = (type: TransactionType, cat: CategoryMeta, budgetLimit?: number) => {
    if (type === 'expense') {
      setExpenseCategories((prev) => [...prev, cat]);
      if (budgetLimit !== undefined) {
        setBudgets((prev) => ({ ...prev, [cat.id]: budgetLimit }));
      }
    } else {
      setIncomeCategories((prev) => [...prev, cat]);
    }
    if (drawerOpen) {
      setForcedCategory({ id: cat.id, type });
    }
  };

  const handleResetFilters = () => {
    setSearch('');
    setTypeFilter('all');
    setCategoryFilter('all');
  };

  const handleOpenCategoryModal = (defaultType: TransactionType) => {
    setCatModalDefaultType(defaultType);
    setCatModalOpen(true);
  };

  return (
    <div className="min-h-screen flex flex-col pb-20 lg:pb-0">
      <Header
        period={period}
        transactions={transactions}
        activeSection={activeDesktopSection}
        onSelectPeriod={setPeriod}
        onSelectSection={setActiveDesktopSection}
        onOpenAddDrawer={handleOpenAddDrawer}
      />

      {/* Desktop Workspace (>= 1024px) */}
      <main className="hidden lg:flex flex-1 max-w-[1320px] w-full mx-auto px-page-margin py-gutter-lg flex-col gap-gutter-lg">
        <KpiSummaryStrip metrics={metrics} variant="desktop" />

        <div className="grid grid-cols-12 gap-gutter-lg items-start">
          <div className="col-span-7 flex flex-col gap-gutter-lg">
            <TrendChartCard
              transactions={transactions}
              period={period}
              trendMode={trendMode}
              onChangeTrendMode={setTrendMode}
            />

            <SpendingStructureCard
              categories={categoryBreakdown}
              totalExpense={metrics.totalExpense}
              selectedCategory={categoryFilter}
              onSelectCategory={setCategoryFilter}
              onClearFilter={() => setCategoryFilter('all')}
              onOpenAddCategory={() => handleOpenCategoryModal('expense')}
            />

            <BudgetTrackerCard
              categories={categoryBreakdown}
              budgets={budgets}
              onUpdateBudget={handleUpdateBudget}
            />
          </div>

          <aside className="col-span-5 flex flex-col gap-gutter-md">
            <AiAssistantCard
              period={period}
              periodTxs={periodTxs}
              metrics={metrics}
              categories={categoryBreakdown}
              expenseCategories={expenseCategories}
              incomeCategories={incomeCategories}
            />

            <TransactionLedgerCard
              periodTxs={periodTxs}
              expenseCategories={expenseCategories}
              incomeCategories={incomeCategories}
              search={search}
              typeFilter={typeFilter}
              categoryFilter={categoryFilter}
              sortBy={sortBy}
              onChangeSearch={setSearch}
              onChangeTypeFilter={setTypeFilter}
              onChangeCategoryFilter={setCategoryFilter}
              onChangeSortBy={setSortBy}
              onResetFilters={handleResetFilters}
              onOpenAdd={handleOpenAddDrawer}
              onEditTx={handleOpenEditDrawer}
              onDeleteTx={handleDeleteTransaction}
            />
          </aside>
        </div>
      </main>

      {/* Mobile Workspace (< 1024px) */}
      <main className="lg:hidden flex-1 px-gutter-md py-gutter-md flex flex-col gap-gutter-md">
        {mobileTab === 'overview' && (
          <div className="flex flex-col gap-gutter-md">
            <KpiSummaryStrip metrics={metrics} variant="mobile" />
            <MobileOverviewPreviews
              categories={categoryBreakdown}
              periodTxs={periodTxs}
              expenseCategories={expenseCategories}
              incomeCategories={incomeCategories}
              onJumpTab={setMobileTab}
              onEditTx={handleOpenEditDrawer}
            />
          </div>
        )}

        {mobileTab === 'ledger' && (
          <TransactionLedgerCard
            periodTxs={periodTxs}
            expenseCategories={expenseCategories}
            incomeCategories={incomeCategories}
            search={search}
            typeFilter={typeFilter}
            categoryFilter={categoryFilter}
            sortBy={sortBy}
            onChangeSearch={setSearch}
            onChangeTypeFilter={setTypeFilter}
            onChangeCategoryFilter={setCategoryFilter}
            onChangeSortBy={setSortBy}
            onResetFilters={handleResetFilters}
            onOpenAdd={handleOpenAddDrawer}
            onEditTx={handleOpenEditDrawer}
            onDeleteTx={handleDeleteTransaction}
          />
        )}

        {mobileTab === 'budgets' && (
          <BudgetTrackerCard
            categories={categoryBreakdown}
            budgets={budgets}
            onUpdateBudget={handleUpdateBudget}
          />
        )}

        {mobileTab === 'analytics' && (
          <div className="flex flex-col gap-gutter-md">
            <AiAssistantCard
              period={period}
              periodTxs={periodTxs}
              metrics={metrics}
              categories={categoryBreakdown}
              expenseCategories={expenseCategories}
              incomeCategories={incomeCategories}
            />

            <TrendChartCard
              transactions={transactions}
              period={period}
              trendMode={trendMode}
              onChangeTrendMode={setTrendMode}
            />

            <SpendingStructureCard
              categories={categoryBreakdown}
              totalExpense={metrics.totalExpense}
              selectedCategory={categoryFilter}
              onSelectCategory={(catId) => {
                setCategoryFilter(catId);
                if (catId !== 'all') {
                  setMobileTab('ledger');
                }
              }}
              onClearFilter={() => setCategoryFilter('all')}
              onOpenAddCategory={() => handleOpenCategoryModal('expense')}
            />
          </div>
        )}
      </main>

      <MobileBottomNav activeTab={mobileTab} onSelectTab={setMobileTab} />

      <TransactionDrawer
        open={drawerOpen}
        editingTx={editingTx}
        defaultDate={defaultDrawerDate}
        expenseCategories={expenseCategories}
        incomeCategories={incomeCategories}
        forcedCategory={forcedCategory}
        onClose={() => setDrawerOpen(false)}
        onSave={handleSaveTransaction}
        onDelete={handleDeleteTransaction}
        onOpenAddCategory={(t) => handleOpenCategoryModal(t)}
      />

      <CategoryModal
        open={catModalOpen}
        defaultType={catModalDefaultType}
        onClose={() => setCatModalOpen(false)}
        onSave={handleSaveCategory}
      />
    </div>
  );
}
