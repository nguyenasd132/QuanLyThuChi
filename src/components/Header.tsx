import React from 'react';
import { Transaction } from '../types/finance';
import { CalendarPicker } from './CalendarPicker';

interface HeaderProps {
  period: string;
  transactions: Transaction[];
  activeSection: string;
  onSelectPeriod: (period: string) => void;
  onSelectSection: (sectionId: string) => void;
  onOpenAddDrawer: () => void;
}

const NAV_LINKS = [
  { id: 'sec-overview', label: 'Tổng quan', icon: 'dashboard' },
  { id: 'sec-trend', label: 'Xu hướng', icon: 'monitoring' },
  { id: 'sec-structure', label: 'Danh mục', icon: 'category' },
  { id: 'sec-budget', label: 'Ngân sách', icon: 'pie_chart' },
  { id: 'sec-ledger', label: 'Lịch sử chi tiêu', icon: 'receipt_long' },
  { id: 'sec-ai', label: 'Trợ lý AI', icon: 'auto_awesome' },
];

export const Header: React.FC<HeaderProps> = ({
  period,
  transactions,
  activeSection,
  onSelectPeriod,
  onSelectSection,
  onOpenAddDrawer,
}) => {
  const handleNavClick = (e: React.MouseEvent<HTMLAnchorElement>, id: string) => {
    e.preventDefault();
    onSelectSection(id);
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <header className="sticky top-0 z-30 bg-light-surface-container-lowest border-b border-light-outline-variant">
      <div className="max-w-[1320px] mx-auto px-gutter-md lg:px-page-margin py-gutter-sm lg:py-gutter-md flex items-center justify-between gap-gutter-sm lg:gap-gutter-md">
        <div className="flex items-center gap-gutter-sm lg:gap-gutter-md min-w-0">
          <div className="w-8 h-8 lg:w-9 lg:h-9 rounded bg-light-primary text-light-on-primary flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-title-md lg:text-title-lg" aria-hidden="true">
              account_balance_wallet
            </span>
          </div>
          <div className="min-w-0">
            <h1 className="font-headline text-title-lg lg:text-headline-md text-light-on-surface leading-tight truncate">
              Sổ Chi Tiêu
            </h1>
            <p className="hidden lg:block font-body text-body-sm text-light-on-surface-variant truncate">
              Sổ cái thu chi cá nhân &amp; dòng tiền dự án
            </p>
            <p className="lg:hidden font-body text-body-sm text-light-on-surface-variant truncate">
              Thu chi cá nhân
            </p>
          </div>
        </div>

        <nav
          aria-label="Điều hướng chính"
          className="hidden lg:flex items-center gap-gutter-xs bg-light-surface-container-low border border-light-outline-variant rounded p-gutter-xs"
        >
          {NAV_LINKS.map((link) => {
            const active = activeSection === link.id;
            return (
              <a
                key={link.id}
                href={`#${link.id}`}
                onClick={(e) => handleNavClick(e, link.id)}
                className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm text-label-md font-label transition-colors duration-state-change border whitespace-nowrap shrink-0 ${
                  active
                    ? 'bg-light-surface-container-lowest text-light-primary border-light-outline-variant'
                    : 'text-light-on-surface-variant hover:text-light-on-surface border-transparent'
                }`}
              >
                <span className="material-symbols-outlined text-body-md" aria-hidden="true">
                  {link.icon}
                </span>
                <span>{link.label}</span>
              </a>
            );
          })}
        </nav>

        <div className="flex items-center gap-gutter-xs lg:gap-gutter-sm shrink-0">
          <CalendarPicker
            period={period}
            transactions={transactions}
            onSelectPeriod={onSelectPeriod}
          />

          <button
            type="button"
            onClick={onOpenAddDrawer}
            aria-label="Thêm giao dịch mới"
            className="inline-flex items-center justify-center gap-gutter-xs lg:gap-gutter-sm px-gutter-sm py-gutter-xs lg:px-gutter-md lg:py-gutter-sm rounded bg-light-primary text-light-on-primary border border-light-primary font-label hover:bg-light-primary-container focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-light-primary active:opacity-90 transition-colors duration-state-change whitespace-nowrap shrink-0"
          >
            <span className="material-symbols-outlined text-title-md lg:text-title-lg" aria-hidden="true">
              add
            </span>
            <span className="hidden lg:inline text-label-lg">Thêm giao dịch</span>
            <span className="lg:hidden text-label-md">Mới</span>
          </button>
        </div>
      </div>
    </header>
  );
};
