import React, { useState } from 'react';
import { CategoryMeta, Transaction } from '../types/finance';
import { CategoryBreakdownItem, getCategoryMeta, PeriodSummaryMetrics } from '../utils/analytics';
import { formatPeriodLabel, formatVND } from '../utils/format';

interface AiAssistantCardProps {
  period: string;
  periodTxs: Transaction[];
  metrics: PeriodSummaryMetrics;
  categories: CategoryBreakdownItem[];
  expenseCategories: CategoryMeta[];
  incomeCategories: CategoryMeta[];
}

export const AiAssistantCard: React.FC<AiAssistantCardProps> = ({
  period,
  periodTxs,
  metrics,
  categories,
  expenseCategories,
  incomeCategories,
}) => {
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [aiReply, setAiReply] = useState<string | null>(null);
  const [aiError, setAiError] = useState<string | null>(null);

  const topCat = categories[0];
  const overCats = categories.filter((c) => c.budgetPct > 100).sort((a, b) => b.budgetPct - a.budgetPct);
  const warnCats = categories.filter((c) => c.budgetPct >= 80 && c.budgetPct <= 100);
  const topPct = metrics.totalExpense > 0 && topCat ? Math.round((topCat.amount / metrics.totalExpense) * 100) : 0;

  const alertText =
    overCats.length > 0
      ? `Có ${overCats.length} danh mục vượt hạn mức: ${overCats.map((c) => `${c.name} (${c.budgetPct}%)`).join(', ')}.`
      : warnCats.length > 0
      ? `${warnCats.length} danh mục sắp chạm ngưỡng (≥80%): ${warnCats.map((c) => c.name).join(', ')}.`
      : 'Tất cả danh mục đều nằm trong ngưỡng ngân sách an toàn.';

  const askGemini = async (mode: 'summary' | 'alerts' | 'tips' | 'custom', customText?: string) => {
    setLoading(true);
    setAiError(null);

    try {
      const response = await fetch('/api/ai/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          mode,
          question: customText,
          periodLabel: formatPeriodLabel(period, false),
          summary: {
            totalIncome: metrics.totalIncome,
            totalExpense: metrics.totalExpense,
            netBalance: metrics.netBalance,
            savingsRate: Math.max(0, metrics.savingsRate),
            transactionCount: periodTxs.length,
            totalBudget: metrics.totalBudget,
            budgetUsedPct: metrics.budgetUsedPct,
          },
          categories: categories.map((c) => ({
            name: c.name,
            spent: c.amount,
            limit: c.limit,
            pct: c.budgetPct,
            count: c.count,
          })),
          recentTransactions: periodTxs
            .slice()
            .sort((a, b) => b.date.localeCompare(a.date))
            .slice(0, 12)
            .map((tx) => ({
              type: tx.type,
              categoryName: getCategoryMeta(tx.category, expenseCategories, incomeCategories).name,
              amount: tx.amount,
              date: tx.date,
              desc: tx.desc,
              note: tx.note,
            })),
        }),
      });

      const data = (await response.json()) as { reply?: string; error?: string };
      if (!response.ok || !data.reply) {
        setAiError(data.error || 'Không thể phân tích dữ liệu lúc này.');
        setAiReply(null);
      } else {
        setAiReply(data.reply);
      }
    } catch {
      setAiError('Không thể kết nối tới máy chủ phân tích AI. Vui lòng thử lại.');
      setAiReply(null);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || loading) return;
    setQuestion('');
    void askGemini('custom', trimmed);
  };

  return (
    <section
      id="sec-ai"
      className="scroll-mt-24 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md lg:p-gutter-lg flex flex-col gap-gutter-sm lg:gap-gutter-md"
    >
      <header className="flex items-center justify-between gap-gutter-sm">
        <div className="flex items-center gap-gutter-sm min-w-0">
          <span className="w-8 h-8 rounded bg-light-primary-container text-light-on-primary-container inline-flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-title-md" aria-hidden="true">auto_awesome</span>
          </span>
          <div className="min-w-0">
            <h2 className="font-body text-title-lg lg:text-headline-sm text-light-on-surface">
              Trợ lý AI Phân tích
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant truncate">
              Nhận xét thông minh từ dữ liệu kỳ đang chọn
            </p>
          </div>
        </div>
        <button
          type="button"
          disabled={loading}
          onClick={() => void askGemini('summary')}
          className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded bg-light-surface-container-low border border-light-outline-variant text-label-sm lg:text-label-md font-label text-light-primary hover:bg-light-surface-container transition-colors duration-state-change shrink-0 disabled:opacity-60"
        >
          <span
            className={`material-symbols-outlined text-body-md ${loading ? 'animate-spin' : ''}`}
            aria-hidden="true"
          >
            refresh
          </span>
          <span className="hidden lg:inline">Phân tích lại</span>
          <span className="lg:hidden">Phân tích</span>
        </button>
      </header>

      <div className="flex flex-col gap-gutter-xs bg-light-surface-container-low border border-light-outline-variant rounded p-gutter-sm lg:p-gutter-md">
        {periodTxs.length === 0 ? (
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Chưa có giao dịch trong kỳ này để AI phân tích.
          </p>
        ) : (
          <>
            <div className="flex items-start gap-gutter-xs">
              <span className="material-symbols-outlined text-body-md text-light-primary shrink-0 mt-0.5" aria-hidden="true">
                insights
              </span>
              <p className="font-body text-body-sm text-light-on-surface">
                <strong>Dòng tiền:</strong> Thu {formatVND(metrics.totalIncome)}, chi {formatVND(metrics.totalExpense)},
                dư ròng {metrics.netBalance >= 0 ? '+' : ''}
                {formatVND(metrics.netBalance)} (tiết kiệm {Math.max(0, metrics.savingsRate)}%).
              </p>
            </div>
            {topCat && topCat.amount > 0 && (
              <div className="flex items-start gap-gutter-xs">
                <span className="material-symbols-outlined text-body-md text-warning shrink-0 mt-0.5" aria-hidden="true">
                  pie_chart
                </span>
                <p className="font-body text-body-sm text-light-on-surface">
                  <strong>Chi lớn nhất:</strong> {topCat.name} chiếm {topPct}% tổng chi ({formatVND(topCat.amount)}).
                </p>
              </div>
            )}
            <div className="flex items-start gap-gutter-xs">
              <span
                className={`material-symbols-outlined text-body-md shrink-0 mt-0.5 ${
                  overCats.length > 0 ? 'text-light-error' : 'text-success'
                }`}
                aria-hidden="true"
              >
                {overCats.length > 0 ? 'warning' : 'verified'}
              </span>
              <p className="font-body text-body-sm text-light-on-surface">
                <strong>Ngân sách:</strong> {alertText}
              </p>
            </div>
          </>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-gutter-xs">
        <button
          type="button"
          disabled={loading}
          onClick={() => void askGemini('summary')}
          className="px-gutter-sm py-gutter-xs rounded-full border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container-low text-label-sm font-label text-light-on-surface transition-colors disabled:opacity-60"
        >
          Tóm tắt kỳ này
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => void askGemini('alerts')}
          className="px-gutter-sm py-gutter-xs rounded-full border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container-low text-label-sm font-label text-light-on-surface transition-colors disabled:opacity-60"
        >
          Cảnh báo vượt mức
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => void askGemini('tips')}
          className="px-gutter-sm py-gutter-xs rounded-full border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container-low text-label-sm font-label text-light-on-surface transition-colors disabled:opacity-60"
        >
          Gợi ý tiết kiệm
        </button>
      </div>

      {loading && (
        <div className="p-gutter-sm rounded bg-light-secondary-container/40 border border-light-outline-variant text-body-sm font-body text-light-on-surface flex items-center gap-gutter-xs">
          <span className="material-symbols-outlined text-body-md text-light-primary animate-spin" aria-hidden="true">
            progress_activity
          </span>
          <span>Đang phân tích dữ liệu thu chi của bạn...</span>
        </div>
      )}

      {!loading && aiError && (
        <div className="p-gutter-sm rounded bg-light-error-container/60 border border-light-error/30 text-body-sm font-body text-light-on-error-container flex items-start gap-gutter-xs">
          <span className="material-symbols-outlined text-body-md shrink-0 mt-0.5" aria-hidden="true">error</span>
          <p>{aiError}</p>
        </div>
      )}

      {!loading && aiReply && (
        <div className="p-gutter-sm rounded bg-light-secondary-container/40 border border-light-outline-variant text-body-sm font-body text-light-on-surface flex items-start gap-gutter-xs">
          <span className="material-symbols-outlined text-body-md text-light-primary shrink-0 mt-0.5" aria-hidden="true">
            smart_toy
          </span>
          <p className="whitespace-pre-line leading-relaxed">{aiReply}</p>
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex items-center gap-gutter-xs">
        <label htmlFor="ai-question-input" className="sr-only">
          Hỏi trợ lý AI về chi tiêu
        </label>
        <input
          id="ai-question-input"
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Hỏi AI về chi tiêu, ngân sách, xu hướng..."
          className="flex-1 px-gutter-sm lg:px-gutter-md py-gutter-xs rounded bg-light-surface-container-lowest border border-light-outline-variant text-body-md font-body text-light-on-surface placeholder:text-light-on-surface-variant focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none min-w-0"
        />
        <button
          type="submit"
          disabled={loading || !question.trim()}
          aria-label="Gửi câu hỏi cho AI"
          className="px-gutter-sm lg:px-gutter-md py-gutter-xs rounded bg-light-primary text-light-on-primary border border-light-primary hover:bg-light-primary-container inline-flex items-center gap-gutter-xs font-label text-label-md shrink-0 disabled:opacity-60"
        >
          <span className="material-symbols-outlined text-title-md" aria-hidden="true">send</span>
          <span className="hidden lg:inline">Hỏi AI</span>
        </button>
      </form>
    </section>
  );
};
