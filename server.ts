import 'dotenv/config';
import express from 'express';
import path from 'path';
import { fileURLToPath } from 'url';
import { createServer as createViteServer } from 'vite';
import { GoogleGenAI, ThinkingLevel } from '@google/genai';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = Number(process.env.PORT) || 3000;

interface AnalyzePayload {
  mode?: 'summary' | 'alerts' | 'tips' | 'custom';
  question?: string;
  periodLabel: string;
  summary: {
    totalIncome: number;
    totalExpense: number;
    netBalance: number;
    savingsRate: number;
    transactionCount: number;
    totalBudget: number;
    budgetUsedPct: number;
  };
  categories: Array<{
    name: string;
    spent: number;
    limit: number;
    pct: number;
    count: number;
  }>;
  recentTransactions: Array<{
    type: 'income' | 'expense';
    categoryName: string;
    amount: number;
    date: string;
    desc: string;
    note?: string;
  }>;
}

function getAiClient(): GoogleGenAI {
  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) {
    throw new Error('MISSING_API_KEY');
  }
  return new GoogleGenAI({
    apiKey,
    httpOptions: {
      headers: {
        'User-Agent': 'aistudio-build',
      },
    },
  });
}

async function startServer() {
  const app = express();
  app.use(express.json({ limit: '1mb' }));

  app.post('/api/ai/analyze', async (req, res) => {
    try {
      const payload = req.body as AnalyzePayload;
      if (!payload || !payload.summary || !payload.periodLabel) {
        res.status(400).json({ error: 'Thiếu dữ liệu tài chính để phân tích.' });
        return;
      }

      let ai: GoogleGenAI;
      try {
        ai = getAiClient();
      } catch {
        res.status(503).json({
          error: 'Chưa cấu hình GEMINI_API_KEY trong phần Settings > Secrets. Vui lòng kiểm tra khóa API để sử dụng Trợ lý AI.',
        });
        return;
      }

      const modeInstructions: Record<string, string> = {
        summary: 'Hãy tóm tắt ngắn gọn tình hình thu chi, tỷ lệ tiết kiệm và điểm nổi bật nhất trong kỳ này.',
        alerts: 'Hãy chỉ ra các danh mục đang vượt hạn mức hoặc sắp chạm ngưỡng cảnh báo (>=80%) và mức độ rủi ro ngân sách.',
        tips: 'Hãy đề xuất 2-3 gợi ý thực tế, cụ thể bằng số tiền VND để tối ưu chi tiêu và tăng tỷ lệ tiết kiệm.',
      };

      const userPrompt =
        payload.mode && payload.mode !== 'custom' && modeInstructions[payload.mode]
          ? modeInstructions[payload.mode]
          : (payload.question || 'Phân tích tổng quan tài chính kỳ này.');

      const contextText = [
        `Kỳ đang xem: ${payload.periodLabel}`,
        `Tổng thu: ${payload.summary.totalIncome.toLocaleString('vi-VN')} ₫`,
        `Tổng chi: ${payload.summary.totalExpense.toLocaleString('vi-VN')} ₫`,
        `Số dư ròng: ${payload.summary.netBalance.toLocaleString('vi-VN')} ₫ (Tỷ lệ tiết kiệm: ${payload.summary.savingsRate}%)`,
        `Tổng ngân sách kỳ: ${payload.summary.totalBudget.toLocaleString('vi-VN')} ₫ (Đã dùng ${payload.summary.budgetUsedPct}%)`,
        `Số giao dịch trong kỳ: ${payload.summary.transactionCount}`,
        '',
        'Chi tiêu theo danh mục:',
        ...payload.categories.map(
          (c) =>
            `- ${c.name}: chi ${c.spent.toLocaleString('vi-VN')} ₫ / hạn mức ${c.limit.toLocaleString('vi-VN')} ₫ (${c.pct}%, ${c.count} giao dịch)`
        ),
        '',
        'Giao dịch gần đây trong kỳ:',
        ...payload.recentTransactions.slice(0, 12).map(
          (t) =>
            `- ${t.date} | ${t.type === 'income' ? 'Thu' : 'Chi'} | ${t.categoryName} | ${t.amount.toLocaleString('vi-VN')} ₫ | ${t.desc}${t.note ? ` (${t.note})` : ''}`
        ),
      ].join('\n');

      const response = await ai.models.generateContent({
        model: 'gemini-4-hydrogen',
        contents: `Dữ liệu sổ chi tiêu:\n${contextText}\n\nYêu cầu của người dùng: ${userPrompt}`,
        config: {
          thinkingConfig: { thinkingLevel: ThinkingLevel.LOW },
          systemInstruction:
            'Bạn là trợ lý tài chính cá nhân thông minh trong ứng dụng Sổ Chi Tiêu. Hãy trả lời bằng tiếng Việt tự nhiên, súc tích (tối đa 3-4 câu hoặc 3 gạch đầu dòng ngắn), dẫn số liệu chính xác theo VND từ dữ liệu được cung cấp. Không bịa đặt số liệu ngoài dữ liệu đã cho, không dùng markdown phức tạp.',
        },
      });

      const reply = response.text?.trim();
      if (!reply) {
        res.status(502).json({ error: 'Trợ lý AI không trả về nội dung. Vui lòng thử lại.' });
        return;
      }

      res.json({ reply });
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : 'Lỗi không xác định';
      if (message.includes('429') || message.includes('RESOURCE_EXHAUSTED')) {
        res.status(429).json({ error: 'Đã vượt giới hạn lượt gọi API AI. Vui lòng thử lại sau ít phút.' });
        return;
      }
      if (message.includes('403') || message.includes('400') || message.includes('API_KEY')) {
        res.status(403).json({ error: 'Khóa API Gemini chưa hợp lệ hoặc chưa có quyền truy cập. Vui lòng kiểm tra trong Settings > Secrets.' });
        return;
      }
      res.status(500).json({ error: 'Không thể kết nối Trợ lý AI lúc này. Vui lòng thử lại sau.' });
    }
  });

  if (process.env.NODE_ENV !== 'production') {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.resolve(__dirname, 'dist');
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`Server listening on http://0.0.0.0:${PORT}`);
  });
}

startServer();
