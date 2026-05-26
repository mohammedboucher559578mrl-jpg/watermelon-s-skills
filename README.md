# VocabularyHunter（词汇猎人）

英文文献生词猎人 — 提取 PDF 生词 → 智能筛选 → 双语生词表 → 间隔复习

## 快速开始

```bash
# 进入技能目录
cd vocabulary-hunter

# 运行（fast 模式，跳过逐个确认）
python vocab_hunter.py

# 指定模式
python vocab_hunter.py --mode batch   # 批量确认
python vocab_hunter.py --mode normal  # 完整确认

# 指定 LLM Provider
python vocab_hunter.py --llm ollama   # 使用 Ollama
python vocab_hunter.py --llm none     # 纯规则判断（无需模型）
```

## 目录结构

```
vocabulary-hunter/
├── SKILL.md              # 详细技能说明
├── vocab_hunter.py       # 主入口
├── config.json           # 配置文件
├── dictionary.json       # 离线词典（1200+词条）
├── scripts/              # 核心模块
│   ├── extract_pdf.py    # PDF 文本提取
│   ├── tokenizer.py      # 分词 + 405 个学术词组
│   ├── prescreen.py      # AI/LLM 预筛
│   ├── dictionary_lookup.py  # 词典查询
│   ├── review_engine.py  # 复习引擎
│   ├── word_bank.py      # 词频库管理
│   └── llm_engine.py     # LLM 抽象层
├── data/                 # 数据目录
└── output/               # 生词表输出
```

## 配置

编辑 `config.json` 选择模式和 LLM Provider：

```json
{
  "mode": "fast",
  "llm_provider": "none"
}
```

## 三种工作模式

| 模式 | 说明 |
|------|------|
| `fast` | 跳过确认，快速刷论文 |
| `batch` | 批量标记，可 a 跳过剩余 |
| `normal` | 完整流程，逐个确认 |

## LLM Provider

| Provider | 说明 |
|----------|------|
| `none` | 纯规则判断，无需任何 API |
| `ollama` | 本地 Ollama 模型 |
| `openai` | OpenAI GPT 系列 |
| `anthropic` | Anthropic Claude 系列 |