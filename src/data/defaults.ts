import { BudgetMap, CategoryMeta, PersistedState, Transaction } from '../types/finance';

export const STORAGE_KEY = 'so_chi_tieu_state_v1';

export const DEFAULT_EXPENSE_CATEGORIES: CategoryMeta[] = [
  { id: 'food', name: 'Ăn uống & Cà phê', icon: 'restaurant', colorClass: 'text-light-primary', bgClass: 'bg-light-primary', hex: '#0037B0' },
  { id: 'housing', name: 'Nhà cửa & Tiện ích', icon: 'home', colorClass: 'text-light-secondary', bgClass: 'bg-light-secondary', hex: '#4D5B94' },
  { id: 'transport', name: 'Di chuyển & Xăng xe', icon: 'directions_car', colorClass: 'text-warning', bgClass: 'bg-warning', hex: '#B45309' },
  { id: 'tools', name: 'Thiết bị & Phần mềm', icon: 'laptop_mac', colorClass: 'text-success', bgClass: 'bg-success', hex: '#15803D' },
  { id: 'lifestyle', name: 'Giải trí & Sức khỏe', icon: 'favorite', colorClass: 'text-accent', bgClass: 'bg-accent', hex: '#E11D48' },
];

export const DEFAULT_INCOME_CATEGORIES: CategoryMeta[] = [
  { id: 'freelance', name: 'Hợp đồng Freelance', icon: 'work', colorClass: 'text-success', bgClass: 'bg-success', hex: '#15803D' },
  { id: 'salary', name: 'Thu nhập cố định', icon: 'payments', colorClass: 'text-light-primary', bgClass: 'bg-light-primary', hex: '#0037B0' },
  { id: 'other_in', name: 'Thưởng & Hoàn tiền', icon: 'savings', colorClass: 'text-light-secondary', bgClass: 'bg-light-secondary', hex: '#4D5B94' },
];

export const DEFAULT_BUDGETS: BudgetMap = {
  food: 4500000,
  housing: 6200000,
  transport: 1800000,
  tools: 2500000,
  lifestyle: 2000000,
};

export const CAT_ICON_OPTIONS: string[] = [
  'shopping_bag', 'school', 'pets', 'flight', 'medical_services', 'savings',
  'sports_esports', 'electric_bolt', 'local_cafe', 'fitness_center', 'card_giftcard', 'trending_up',
];

export const CAT_COLOR_OPTIONS: Array<{ hex: string; colorClass: string; bgClass: string; label: string }> = [
  { hex: '#0037B0', colorClass: 'text-light-primary', bgClass: 'bg-light-primary', label: 'Xanh dương' },
  { hex: '#4D5B94', colorClass: 'text-light-secondary', bgClass: 'bg-light-secondary', label: 'Xanh lam' },
  { hex: '#B45309', colorClass: 'text-warning', bgClass: 'bg-warning', label: 'Vàng hổ phách' },
  { hex: '#15803D', colorClass: 'text-success', bgClass: 'bg-success', label: 'Xanh lá' },
  { hex: '#E11D48', colorClass: 'text-accent', bgClass: 'bg-accent', label: 'Đỏ hồng' },
  { hex: '#0D9488', colorClass: 'text-info', bgClass: 'bg-info', label: 'Ngọc lam' },
];

export const DEFAULT_TRANSACTIONS: Transaction[] = [
  // Tháng 12/2026
  { id: 'tx1', type: 'income', category: 'freelance', amount: 18500000, date: '2026-12-02', desc: 'Tạm ứng thiết kế App FinTech', note: 'Dự án FinTech' },
  { id: 'tx2', type: 'expense', category: 'housing', amount: 5500000, date: '2026-12-03', desc: 'Tiền thuê căn hộ studio', note: 'Cố định hàng tháng' },
  { id: 'tx3', type: 'expense', category: 'housing', amount: 780000, date: '2026-12-04', desc: 'Điện, nước & Internet cáp quang', note: '' },
  { id: 'tx4', type: 'expense', category: 'tools', amount: 1190000, date: '2026-12-05', desc: 'Gia hạn Figma Professional & Adobe', note: 'Chi phí công việc' },
  { id: 'tx5', type: 'expense', category: 'food', amount: 420000, date: '2026-12-06', desc: 'Đi siêu thị thực phẩm tuần 1', note: '' },
  { id: 'tx6', type: 'expense', category: 'transport', amount: 350000, date: '2026-12-07', desc: 'Đổ xăng & gửi xe tuần', note: '' },
  { id: 'tx7', type: 'income', category: 'freelance', amount: 11200000, date: '2026-12-09', desc: 'Nghiệm thu Landing Page B2B', note: 'Dự án SaaS' },
  { id: 'tx8', type: 'expense', category: 'food', amount: 1650000, date: '2026-12-10', desc: 'Ăn uống & tiếp khách tuần 2', note: '' },
  { id: 'tx9', type: 'expense', category: 'lifestyle', amount: 1450000, date: '2026-12-11', desc: 'Gói tập gym & khám nha khoa', note: '' },
  { id: 'tx10', type: 'expense', category: 'tools', amount: 1680000, date: '2026-12-12', desc: 'Mua bàn phím cơ & cáp Thunderbolt', note: 'Nâng cấp góc làm việc' },
  { id: 'tx11', type: 'expense', category: 'food', amount: 1890000, date: '2026-12-13', desc: 'Cà phê làm việc & ăn tối cuối tuần', note: '' },
  { id: 'tx12', type: 'expense', category: 'transport', amount: 1120000, date: '2026-12-13', desc: 'Grab đi họp khách hàng & bảo dưỡng xe', note: '' },
  { id: 'tx13', type: 'expense', category: 'lifestyle', amount: 720000, date: '2026-12-13', desc: 'Mua sách thiết kế & vé xem phim', note: '' },

  // Tháng 11/2026
  { id: 'tx14', type: 'income', category: 'freelance', amount: 24000000, date: '2026-11-05', desc: 'Thiết kế hệ thống UI E-commerce', note: 'Dự án Retail' },
  { id: 'tx15', type: 'expense', category: 'housing', amount: 6150000, date: '2026-11-03', desc: 'Thuê nhà + điện nước tháng 11', note: '' },
  { id: 'tx16', type: 'expense', category: 'food', amount: 4100000, date: '2026-11-14', desc: 'Ăn uống & cà phê tháng 11', note: '' },
  { id: 'tx17', type: 'expense', category: 'transport', amount: 1400000, date: '2026-11-18', desc: 'Di chuyển nội thành', note: '' },
  { id: 'tx18', type: 'expense', category: 'tools', amount: 1200000, date: '2026-11-20', desc: 'Tên miền & hosting cá nhân', note: '' },
  { id: 'tx19', type: 'expense', category: 'lifestyle', amount: 1850000, date: '2026-11-25', desc: 'Du lịch ngắn ngày Đà Lạt', note: '' },

  // Tháng 10/2026
  { id: 'tx20', type: 'income', category: 'freelance', amount: 21500000, date: '2026-10-08', desc: 'Tư vấn UX & Prototype', note: 'Dự án EduTech' },
  { id: 'tx21', type: 'expense', category: 'housing', amount: 6100000, date: '2026-10-03', desc: 'Thuê nhà & tiện ích tháng 10', note: '' },
  { id: 'tx22', type: 'expense', category: 'food', amount: 3950000, date: '2026-10-15', desc: 'Ăn uống sinh hoạt tháng 10', note: '' },
  { id: 'tx23', type: 'expense', category: 'transport', amount: 1350000, date: '2026-10-21', desc: 'Xăng xe & gửi xe', note: '' },
  { id: 'tx24', type: 'expense', category: 'tools', amount: 950000, date: '2026-10-24', desc: 'Phần mềm bản quyền', note: '' },
  { id: 'tx25', type: 'expense', category: 'lifestyle', amount: 1600000, date: '2026-10-28', desc: 'Thể thao & giải trí', note: '' },

  // Tháng 7-9/2026 (cho biểu đồ 6 tháng)
  { id: 'tx26', type: 'income', category: 'freelance', amount: 26800000, date: '2026-09-10', desc: 'Hợp đồng thiết kế Portal', note: '' },
  { id: 'tx27', type: 'expense', category: 'food', amount: 13200000, date: '2026-09-18', desc: 'Tổng chi sinh hoạt tháng 9', note: '' },
  { id: 'tx28', type: 'income', category: 'freelance', amount: 19200000, date: '2026-08-12', desc: 'Thiết kế nhận diện thương hiệu', note: '' },
  { id: 'tx29', type: 'expense', category: 'housing', amount: 12400000, date: '2026-08-19', desc: 'Tổng chi sinh hoạt tháng 8', note: '' },
  { id: 'tx30', type: 'income', category: 'salary', amount: 22000000, date: '2026-07-15', desc: 'Thu nhập dự án tháng 7', note: '' },
  { id: 'tx31', type: 'expense', category: 'housing', amount: 14100000, date: '2026-07-22', desc: 'Tổng chi sinh hoạt tháng 7', note: '' },
];

export function loadPersistedState(): {
  transactions: Transaction[];
  budgets: BudgetMap;
  expenseCategories: CategoryMeta[];
  incomeCategories: CategoryMeta[];
} {
  const expenseCategories = [...DEFAULT_EXPENSE_CATEGORIES];
  const incomeCategories = [...DEFAULT_INCOME_CATEGORIES];
  let transactions = [...DEFAULT_TRANSACTIONS];
  let budgets: BudgetMap = { ...DEFAULT_BUDGETS };

  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<PersistedState>;
      if (Array.isArray(parsed.transactions)) {
        transactions = parsed.transactions;
      }
      if (parsed.budgets && typeof parsed.budgets === 'object') {
        budgets = { ...DEFAULT_BUDGETS, ...parsed.budgets };
      }
      if (Array.isArray(parsed.customExpenseCats)) {
        parsed.customExpenseCats.forEach((c) => {
          if (!expenseCategories.some((x) => x.id === c.id)) {
            expenseCategories.push({ ...c, isCustom: true });
          }
        });
      }
      if (Array.isArray(parsed.customIncomeCats)) {
        parsed.customIncomeCats.forEach((c) => {
          if (!incomeCategories.some((x) => x.id === c.id)) {
            incomeCategories.push({ ...c, isCustom: true });
          }
        });
      }
    }
  } catch {
    // Fallback safely to defaults if storage is unavailable or corrupted
  }

  return { transactions, budgets, expenseCategories, incomeCategories };
}

export function savePersistedState(
  transactions: Transaction[],
  budgets: BudgetMap,
  expenseCategories: CategoryMeta[],
  incomeCategories: CategoryMeta[]
): void {
  try {
    const defaultExpIds = new Set(DEFAULT_EXPENSE_CATEGORIES.map((c) => c.id));
    const defaultIncIds = new Set(DEFAULT_INCOME_CATEGORIES.map((c) => c.id));
    const payload: PersistedState = {
      transactions,
      budgets,
      customExpenseCats: expenseCategories.filter((c) => !defaultExpIds.has(c.id)),
      customIncomeCats: incomeCategories.filter((c) => !defaultIncIds.has(c.id)),
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
  } catch {
    // Ignore storage quota errors gracefully
  }
}
