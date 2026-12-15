import React, { useEffect, useState } from 'react';
import { CAT_COLOR_OPTIONS, CAT_ICON_OPTIONS } from '../data/defaults';
import { CategoryMeta, TransactionType } from '../types/finance';

interface CategoryModalProps {
  open: boolean;
  defaultType: TransactionType;
  onClose: () => void;
  onSave: (type: TransactionType, cat: CategoryMeta, budgetLimit?: number) => void;
}

export const CategoryModal: React.FC<CategoryModalProps> = ({
  open,
  defaultType,
  onClose,
  onSave,
}) => {
  const [catType, setCatType] = useState<TransactionType>(defaultType);
  const [name, setName] = useState('');
  const [selectedIcon, setSelectedIcon] = useState(CAT_ICON_OPTIONS[0]);
  const [selectedColorIdx, setSelectedColorIdx] = useState(0);
  const [budgetInput, setBudgetInput] = useState('1500000');

  useEffect(() => {
    if (open) {
      setCatType(defaultType);
      setName('');
      setSelectedIcon(CAT_ICON_OPTIONS[0]);
      setSelectedColorIdx(0);
      setBudgetInput('1500000');
    }
  }, [open, defaultType]);

  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && open) onClose();
    };
    document.addEventListener('keydown', handleEsc);
    return () => document.removeEventListener('keydown', handleEsc);
  }, [open, onClose]);

  if (!open) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;
    const colorMeta = CAT_COLOR_OPTIONS[selectedColorIdx] || CAT_COLOR_OPTIONS[0];
    const newCat: CategoryMeta = {
      id: `cat_${Date.now()}`,
      name: trimmed,
      icon: selectedIcon,
      colorClass: colorMeta.colorClass,
      bgClass: colorMeta.bgClass,
      hex: colorMeta.hex,
      isCustom: true,
    };
    const limit = catType === 'expense' ? Math.max(100000, Number(budgetInput) || 1500000) : undefined;
    onSave(catType, newCat, limit);
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-light-on-surface/40 flex items-center justify-center p-gutter-md"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="cat-modal-title"
        className="w-full max-w-md bg-light-surface-container-lowest border border-light-outline-variant rounded-md shadow-lg flex flex-col"
      >
        <form onSubmit={handleSubmit} className="flex flex-col">
          <header className="px-gutter-lg py-gutter-md border-b border-light-outline-variant flex items-center justify-between gap-gutter-sm">
            <div>
              <h2 id="cat-modal-title" className="font-headline text-headline-sm text-light-on-surface">
                Thêm danh mục tùy ý
              </h2>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Tạo danh mục thu hoặc chi mới cho sổ của bạn
              </p>
            </div>
            <button
              type="button"
              aria-label="Đóng hộp thoại"
              onClick={onClose}
              className="w-8 h-8 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface-variant hover:text-light-on-surface inline-flex items-center justify-center"
            >
              <span className="material-symbols-outlined text-title-md" aria-hidden="true">close</span>
            </button>
          </header>

          <div className="p-gutter-lg flex flex-col gap-gutter-md">
            <div className="flex flex-col gap-gutter-xs">
              <span className="font-label text-label-md text-light-on-surface">Loại danh mục</span>
              <div className="grid grid-cols-2 gap-gutter-sm">
                <button
                  type="button"
                  onClick={() => setCatType('expense')}
                  className={`py-gutter-xs px-gutter-sm rounded border font-label text-label-md transition-colors ${
                    catType === 'expense'
                      ? 'bg-light-tertiary-container text-light-on-tertiary-container border-light-tertiary'
                      : 'bg-light-surface-container-lowest text-light-on-surface-variant border-light-outline-variant'
                  }`}
                >
                  Chi tiêu
                </button>
                <button
                  type="button"
                  onClick={() => setCatType('income')}
                  className={`py-gutter-xs px-gutter-sm rounded border font-label text-label-md transition-colors ${
                    catType === 'income'
                      ? 'bg-success-container text-on-success-container border-success'
                      : 'bg-light-surface-container-lowest text-light-on-surface-variant border-light-outline-variant'
                  }`}
                >
                  Thu nhập
                </button>
              </div>
            </div>

            <label className="flex flex-col gap-gutter-xs">
              <span className="font-label text-label-md text-light-on-surface">Tên danh mục</span>
              <input
                type="text"
                required
                autoFocus
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Ví dụ: Đầu tư, Học tập, Thú cưng..."
                className="w-full px-gutter-md py-gutter-sm rounded bg-light-surface-container-lowest border border-light-outline-variant text-body-md font-body text-light-on-surface focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
              />
            </label>

            <div className="flex flex-col gap-gutter-xs">
              <span className="font-label text-label-md text-light-on-surface">Biểu tượng</span>
              <div className="grid grid-cols-6 gap-gutter-xs">
                {CAT_ICON_OPTIONS.map((ic) => {
                  const active = ic === selectedIcon;
                  return (
                    <button
                      key={ic}
                      type="button"
                      onClick={() => setSelectedIcon(ic)}
                      className={`h-9 rounded border inline-flex items-center justify-center transition-colors ${
                        active
                          ? 'bg-light-primary text-light-on-primary border-light-primary'
                          : 'bg-light-surface-container-lowest text-light-on-surface-variant border-light-outline-variant hover:text-light-on-surface'
                      }`}
                    >
                      <span className="material-symbols-outlined text-title-md" aria-hidden="true">{ic}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="flex flex-col gap-gutter-xs">
              <span className="font-label text-label-md text-light-on-surface">Màu nhận diện</span>
              <div className="flex items-center gap-gutter-sm">
                {CAT_COLOR_OPTIONS.map((col, idx) => {
                  const active = idx === selectedColorIdx;
                  return (
                    <button
                      key={col.hex}
                      type="button"
                      aria-label={col.label}
                      title={col.label}
                      onClick={() => setSelectedColorIdx(idx)}
                      className={`w-8 h-8 rounded-full inline-flex items-center justify-center border-2 transition-transform ${
                        active ? 'border-light-on-surface scale-110' : 'border-transparent hover:scale-105'
                      }`}
                      style={{ backgroundColor: col.hex }}
                    >
                      {active && (
                        <span className="material-symbols-outlined text-body-md text-light-on-primary" aria-hidden="true">
                          check
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>

            {catType === 'expense' && (
              <label className="flex flex-col gap-gutter-xs">
                <span className="font-label text-label-md text-light-on-surface">Hạn mức ngân sách tháng (VND)</span>
                <input
                  type="number"
                  min="100000"
                  step="100000"
                  value={budgetInput}
                  onChange={(e) => setBudgetInput(e.target.value)}
                  className="w-full px-gutter-md py-gutter-sm rounded bg-light-surface-container-lowest border border-light-outline-variant font-mono text-mono-md text-light-on-surface focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
                />
              </label>
            )}
          </div>

          <footer className="px-gutter-lg py-gutter-md border-t border-light-outline-variant bg-light-surface-container-low flex items-center justify-end gap-gutter-sm">
            <button
              type="button"
              onClick={onClose}
              className="px-gutter-md py-gutter-sm rounded bg-light-surface-container-lowest text-light-on-surface border border-light-outline-variant font-label text-label-md hover:bg-light-surface-container"
            >
              Hủy
            </button>
            <button
              type="submit"
              className="px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary border border-light-primary font-label text-label-md hover:bg-light-primary-container"
            >
              Lưu danh mục
            </button>
          </footer>
        </form>
      </div>
    </div>
  );
};
