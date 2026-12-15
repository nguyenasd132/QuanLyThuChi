import React, { useEffect, useState } from 'react';
import { CategoryMeta, Transaction, TransactionType } from '../types/finance';

interface TransactionDrawerProps {
  open: boolean;
  editingTx: Transaction | null;
  defaultDate: string;
  expenseCategories: CategoryMeta[];
  incomeCategories: CategoryMeta[];
  forcedCategory?: { id: string; type: TransactionType } | null;
  onClose: () => void;
  onSave: (tx: Omit<Transaction, 'id'>, existingId?: string) => void;
  onDelete: (id: string) => void;
  onOpenAddCategory: (type: TransactionType) => void;
}

export const TransactionDrawer: React.FC<TransactionDrawerProps> = ({
  open,
  editingTx,
  defaultDate,
  expenseCategories,
  incomeCategories,
  forcedCategory,
  onClose,
  onSave,
  onDelete,
  onOpenAddCategory,
}) => {
  const [type, setType] = useState<TransactionType>('expense');
  const [amount, setAmount] = useState('');
  const [category, setCategory] = useState('');
  const [date, setDate] = useState(defaultDate);
  const [desc, setDesc] = useState('');
  const [note, setNote] = useState('');

  useEffect(() => {
    if (!open) return;
    if (editingTx) {
      setType(editingTx.type);
      setAmount(String(editingTx.amount));
      setCategory(editingTx.category);
      setDate(editingTx.date);
      setDesc(editingTx.desc);
      setNote(editingTx.note || '');
    } else {
      setType('expense');
      setAmount('');
      setCategory(expenseCategories[0]?.id || 'food');
      setDate(defaultDate);
      setDesc('');
      setNote('');
    }
  }, [open, editingTx, defaultDate, expenseCategories]);

  useEffect(() => {
    if (forcedCategory && open) {
      setType(forcedCategory.type);
      setCategory(forcedCategory.id);
    }
  }, [forcedCategory, open]);

  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && open) onClose();
    };
    document.addEventListener('keydown', handleEsc);
    return () => document.removeEventListener('keydown', handleEsc);
  }, [open, onClose]);

  if (!open) return null;

  const activeCategories = type === 'expense' ? expenseCategories : incomeCategories;

  const handleTypeSwitch = (nextType: TransactionType) => {
    setType(nextType);
    const list = nextType === 'expense' ? expenseCategories : incomeCategories;
    if (!list.some((c) => c.id === category)) {
      setCategory(list[0]?.id || '');
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const numericAmount = Number(amount);
    if (!numericAmount || !date || !desc.trim() || !category) return;
    onSave(
      {
        type,
        category,
        amount: numericAmount,
        date,
        desc: desc.trim(),
        note: note.trim(),
      },
      editingTx?.id
    );
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-40 bg-light-on-surface/35 flex items-end lg:items-stretch justify-center lg:justify-end"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="drawer-title"
        className="w-full max-w-md bg-light-surface-container-lowest border-t lg:border-t-0 lg:border-l border-light-outline-variant rounded-t-xl lg:rounded-none max-h-[90vh] lg:max-h-none lg:min-h-screen flex flex-col justify-between overflow-y-auto shadow-lg"
      >
        <form onSubmit={handleSubmit} className="flex flex-col flex-1 justify-between">
          <div className="p-gutter-md lg:p-gutter-lg flex flex-col gap-gutter-md lg:gap-gutter-lg">
            <header className="flex items-center justify-between gap-gutter-sm pb-gutter-sm lg:pb-gutter-md border-b border-light-outline-variant">
              <div>
                <h2 id="drawer-title" className="font-headline text-headline-md text-light-on-surface">
                  {editingTx ? 'Chỉnh sửa giao dịch' : 'Thêm giao dịch mới'}
                </h2>
                <p className="hidden lg:block font-body text-body-sm text-light-on-surface-variant">
                  Ghi nhận khoản thu hoặc chi vào sổ cái
                </p>
              </div>
              <button
                type="button"
                aria-label="Đóng biểu mẫu"
                onClick={onClose}
                className="inline-flex items-center justify-center w-8 h-8 rounded bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant hover:bg-light-surface-container-low hover:text-light-on-surface"
              >
                <span className="material-symbols-outlined text-title-lg" aria-hidden="true">close</span>
              </button>
            </header>

            <div className="flex flex-col gap-gutter-xs">
              <span className="font-label text-label-md text-light-on-surface">Loại giao dịch</span>
              <div className="grid grid-cols-2 gap-gutter-sm">
                <button
                  type="button"
                  onClick={() => handleTypeSwitch('expense')}
                  className={`py-gutter-sm px-gutter-md rounded border font-label text-label-md lg:text-label-lg flex items-center justify-center gap-gutter-xs transition-colors ${
                    type === 'expense'
                      ? 'bg-light-tertiary-container text-light-on-tertiary-container border-light-tertiary'
                      : 'bg-light-surface-container-lowest text-light-on-surface-variant border-light-outline-variant'
                  }`}
                >
                  <span className="material-symbols-outlined text-title-md" aria-hidden="true">arrow_upward</span>
                  <span>Chi tiêu</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleTypeSwitch('income')}
                  className={`py-gutter-sm px-gutter-md rounded border font-label text-label-md lg:text-label-lg flex items-center justify-center gap-gutter-xs transition-colors ${
                    type === 'income'
                      ? 'bg-success-container text-on-success-container border-success'
                      : 'bg-light-surface-container-lowest text-light-on-surface-variant border-light-outline-variant'
                  }`}
                >
                  <span className="material-symbols-outlined text-title-md" aria-hidden="true">arrow_downward</span>
                  <span>Thu nhập</span>
                </button>
              </div>
            </div>

            <label className="flex flex-col gap-gutter-xs">
              <span className="font-label text-label-md text-light-on-surface">Số tiền (VND)</span>
              <input
                type="number"
                min="1000"
                step="1000"
                required
                autoFocus
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="Ví dụ: 150000"
                className="w-full px-gutter-md py-gutter-sm rounded bg-light-surface-container-lowest border border-light-outline-variant font-mono text-mono-md text-light-on-surface focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
              />
            </label>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-sm lg:grid-cols-1 lg:gap-gutter-md">
              <div className="flex flex-col gap-gutter-xs">
                <div className="flex items-center justify-between gap-gutter-xs">
                  <label htmlFor="tx-category-input" className="font-label text-label-md text-light-on-surface">
                    Danh mục
                  </label>
                  <button
                    type="button"
                    onClick={() => onOpenAddCategory(type)}
                    className="inline-flex items-center gap-gutter-xs text-label-sm font-label text-light-primary hover:underline"
                  >
                    <span className="material-symbols-outlined text-body-sm" aria-hidden="true">add</span>
                    <span>Tạo danh mục mới</span>
                  </button>
                </div>
                <select
                  id="tx-category-input"
                  required
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full px-gutter-sm lg:px-gutter-md py-gutter-sm rounded bg-light-surface-container-lowest border border-light-outline-variant text-body-md font-body text-light-on-surface focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
                >
                  {activeCategories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>

              <label className="flex flex-col gap-gutter-xs">
                <span className="font-label text-label-md text-light-on-surface">Ngày giao dịch</span>
                <input
                  type="date"
                  required
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  className="w-full px-gutter-sm lg:px-gutter-md py-gutter-sm rounded bg-light-surface-container-lowest border border-light-outline-variant font-mono text-mono-sm lg:text-mono-md text-light-on-surface focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
                />
              </label>
            </div>

            <label className="flex flex-col gap-gutter-xs">
              <span className="font-label text-label-md text-light-on-surface">Mô tả / Nội dung</span>
              <input
                type="text"
                required
                value={desc}
                onChange={(e) => setDesc(e.target.value)}
                placeholder="Ví dụ: Ăn trưa cùng khách hàng"
                className="w-full px-gutter-md py-gutter-sm rounded bg-light-surface-container-lowest border border-light-outline-variant text-body-md font-body text-light-on-surface focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
              />
            </label>

            <label className="flex flex-col gap-gutter-xs">
              <span className="font-label text-label-md text-light-on-surface">Dự án hoặc ghi chú (tùy chọn)</span>
              <input
                type="text"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Ví dụ: Dự án Website KiotViet"
                className="w-full px-gutter-md py-gutter-sm rounded bg-light-surface-container-lowest border border-light-outline-variant text-body-md font-body text-light-on-surface focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
              />
            </label>
          </div>

          <footer className="p-gutter-md lg:p-gutter-lg border-t border-light-outline-variant bg-light-surface-container-low flex items-center justify-between gap-gutter-sm">
            {editingTx && (
              <button
                type="button"
                onClick={() => {
                  onDelete(editingTx.id);
                  onClose();
                }}
                className="px-gutter-md py-gutter-sm rounded bg-light-error text-light-on-error border border-light-error font-label text-label-md lg:text-label-lg hover:opacity-90"
              >
                Xóa
              </button>
            )}
            <div className="flex items-center gap-gutter-sm ml-auto">
              <button
                type="button"
                onClick={onClose}
                className="px-gutter-md py-gutter-sm rounded bg-light-surface-container-lowest text-light-on-surface border border-light-outline-variant font-label text-label-md lg:text-label-lg hover:bg-light-surface-container"
              >
                Hủy bỏ
              </button>
              <button
                type="submit"
                className="px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary border border-light-primary font-label text-label-md lg:text-label-lg hover:bg-light-primary-container"
              >
                Lưu giao dịch
              </button>
            </div>
          </footer>
        </form>
      </div>
    </div>
  );
};
