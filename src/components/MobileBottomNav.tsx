import React from 'react';
import { MobileTab } from '../types/finance';

interface MobileBottomNavProps {
  activeTab: MobileTab;
  onSelectTab: (tab: MobileTab) => void;
}

const TABS: Array<{ id: MobileTab; label: string; icon: string }> = [
  { id: 'overview', label: 'Tổng quan', icon: 'dashboard' },
  { id: 'ledger', label: 'Lịch sử', icon: 'receipt_long' },
  { id: 'budgets', label: 'Ngân sách', icon: 'pie_chart' },
  { id: 'analytics', label: 'Phân tích', icon: 'bar_chart' },
];

export const MobileBottomNav: React.FC<MobileBottomNavProps> = ({ activeTab, onSelectTab }) => {
  return (
    <nav
      aria-label="Điều hướng di động"
      className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-light-surface-container-lowest border-t border-light-outline-variant px-gutter-sm py-gutter-xs grid grid-cols-4 gap-gutter-xs"
    >
      {TABS.map((tab) => {
        const active = activeTab === tab.id;
        return (
          <button
            key={tab.id}
            type="button"
            aria-current={active ? 'page' : undefined}
            onClick={() => onSelectTab(tab.id)}
            className={`flex flex-col items-center justify-center gap-gutter-xs py-gutter-xs rounded transition-colors duration-state-change ${
              active
                ? 'text-light-primary bg-light-surface-container-low'
                : 'text-light-on-surface-variant hover:text-light-primary'
            }`}
          >
            <span className="material-symbols-outlined text-title-md" aria-hidden="true">
              {tab.icon}
            </span>
            <span className="font-label text-label-sm">{tab.label}</span>
          </button>
        );
      })}
    </nav>
  );
};
