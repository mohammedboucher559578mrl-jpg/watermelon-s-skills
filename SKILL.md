---
name: vocabulary-hunter
description: 英文文献生词猎人 - 提取PDF生词 → 智能筛选 → 交互确认 → 双语生词表 → 间隔复习（五星评级）
version: 2.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [vocabulary, english-learning, pdf, academic, review, ollama, openai]
    complexity: high
    input: PDF/TXT/DOCX files
    output: Markdown vocabulary lists + review queue
---

# VocabularyHunter（词汇猎人）v2.0

## 核心定位

随着你阅读英文文献而"变聪明"的生词工具。每次投入新论文，系统参照历史积累优先展示对你个人最重要的词。

## 核心特性

- **PDF 为主**：支持 pdfplumber 文本提取，marker-pdf OCR 备选
- **离线词典**：预置 1200+ 学术高频词（含音标/释义），查不到的再提示手动补充
- **Rich 彩色 TUI**：终端内交互，无需浏览器
- **双语输出**：生词表含中文 + 英文释义
- **五星分级**：1-5 星重要度，基于全局频率 + 文中频率 + 复习准确率
- **记忆锚点**：每复习 10 词 = 1 锚点，提示记忆进度
- **增量成长**：跨论文累计词频，新论文处理时智能排序
- **多模式运行**：支持 fast/batch/normal 三种工作模式
- **LLM 可插拔**：无需模型（规则判断）或接入 Ollama/OpenAI/Anthropic

## 工作模式

| 模式 | 说明 | 适用场景 |
|------|------|----------|
| `fast` | 跳过逐个确认，候选词直连词典 → 生词表 → 复习 | 快速浏览论文，追求效率 |
| `batch` | 每批50词，逐个 y/n/回车跳过，可按 a 剩余全认识 | 保持一定掌控感，不想完全放弃确认 |
| `normal` | 完整流程，每批30词，逐个确认 | 仔细学习，愿意花时间 |

## LLM Provider 配置

| Provider | 说明 | 配置项 |
|----------|------|--------|
| `none`（默认） | 基于规则的离线判断，零外部依赖 | 仅用 `llm_provider: "none"` |
| `ollama` | 本地 Ollama 模型 | 需启动 `ollama serve`，配置 `ollama_url/model` |
| `openai` | OpenAI API (GPT-4o-mini 等) | 需设置 `openai_api_key` |
| `anthropic` | Anthropic API (Claude 等) | 需设置 `anthropic_api_key` |

## 目录结构

```
~/my-skills/vocabulary-hunter/
├── SKILL.md
├── vocab_hunter.py           # 主入口（支持 --mode / --llm）
├── config.json              # 配置文件（模式 + LLM Provider）
├── dictionary.json          # 离线词典（含KK音标/中英释义）
├── scripts/
│   ├── extract_pdf.py       # PDF 文本提取
│   ├── tokenizer.py         # 分词 + 词组检测（405个学术词组）
│   ├── prescreen.py         # AI 预筛（接入 LLM 引擎）
│   ├── dictionary_lookup.py # 词典查询
│   ├── review_engine.py     # 复习引擎
│   ├── word_bank.py         # 全局词频库管理
│   └── llm_engine.py        # LLM 抽象层（Ollama/OpenAI/Anthropic/Mock）
├── data/
│   ├── global_word_freq.json # 全局词频（跨论文累计）
│   ├── review_queue.json    # 复习队列
│   └── known_words.json     # 认识词库
└── output/                   # 生词表输出目录
```

## 使用流程

### 1. 配置（可选）

编辑 `config.json`：

```json
{
  "mode": "fast",
  "llm_provider": "none",
  "ollama_url": "http://localhost:11434",
  "ollama_model": "qwen2.5"
}
```

### 2. 放置 PDF

```bash
cp paper.pdf ~/my-skills/vocabulary-hunter/input/
```

### 3. 运行

```bash
# 使用默认配置（config.json）
python vocab_hunter.py

# 指定模式（覆盖 config.json）
python vocab_hunter.py --mode batch

# 指定 LLM Provider
python vocab_hunter.py --llm ollama --mode fast

# 直接进入复习
python vocab_hunter.py --review
```

### 4. 主流程步骤

```
[1] 提取文本 → [2] 分词/词组检测 → [3] LLM预筛
→ [4] 交互确认（batch/normal模式）/ 跳过（fast模式）
→ [5] 词典查询 → [6] 生成生词表
→ [7] 更新全局词频 → [8] 进入复习队列
```

### 5. 复习流程

- 单独文档 `review_mode.md` 展示待复习词
- 每 10 词 = 1 记忆锚点（显示进度：■■■□□□□□□□ 3/10）
- 操作：空格=显示答案 / d=已掌握 / s=仍陌生 / q=退出
- 复习结束后更新全局词频权重

## 交互命令

### 候选词确认阶段（batch/normal模式）

| 命令 | 含义 |
|------|------|
| `y` | 认识这个词，加入已知库 |
| `n` | 不认识，加入生词表 |
| `回车` | 不确定，默认不认识 |
| `a` | batch模式专属：剩余词全标记为认识 |
| `q` | 退出并跳过剩余词 |

### 复习阶段

| 命令 | 含义 |
|------|------|
| `空格` | 显示答案，继续下一个 |
| `d` | 已掌握，从队列移除 |
| `s` | 仍陌生，降低权重 |
| `q` | 退出复习 |

## 输出格式

### 生词表 (vocab_[论文名]_unknown.md)

```markdown
# 生词表：paper_title

## 词汇（按原文顺序排列）

### ★★★☆☆ molecular dynamics
- **KK音标**: /məˈlek·jə·lər daɪˈnæm·ɪks/
- **词性**: n. (phrase)
- **文中意思**: 分子动力学——一种通过数值模拟研究分子运动规律的计算方法
- **其他意思**: Molecular physics subfield studying molecular motions
- **例句**: "We performed **molecular dynamics** simulations using GROMACS 2023."
- **来源**: p.3, §2
```

### 复习模式

```markdown
# 复习模式 | 待复习: 47词 | 锚点: 4/10

## [■■■□□□□□□□] 锚点 3/10

### ★★★★☆ binding affinity
/ˈbaɪn·dɪŋ əˈfɪn·ə·ti/

<details>
<summary>点击查看答案</summary>

**中文**: 结合亲和力——配体与受体结合强度的定量描述
**英文**: The strength of interaction between a ligand and its receptor
**例句**: "The **binding affinity** was measured as Kd = 15 nM."
</details>

---

[空格: 继续] [d: 已掌握] [s: 仍陌生] [q: 退出]
```

## 全局词频数据结构

```json
{
  "molecular_dynamics": {
    "freq": 5,
    "papers": ["gamd_WT", "phoq_paper", "desK_paper"],
    "star": 4,
    "last_seen": "2026-05-26",
    "last_reviewed": "2026-05-26",
    "review_count": 3,
    "correct_count": 2
  }
}
```

## 五星评级规则（v2.0 新增复习准确率惩罚）

| 星级 | 条件 | 含义 |
|------|------|------|
| ★☆☆☆☆ | freq=1 且 文中freq=1 | 低频陌生词 |
| ★★☆☆☆ | freq≤3 或 文中freq=2 | 普通生词 |
| ★★★☆☆ | freq=4-6 | 中等重要 |
| ★★★★☆ | freq≥7 或 3篇+论文出现 | 核心词汇 |
| ★★★★★ | freq≥10 或 5篇+论文出现 | 高频核心词 |

**复习惩罚**：复习3次以上且正确率<50% 降一级；复习6次仍全错 → 降至1星（始终记不住的词不虚高）

## 已知限制

- OCR 需要 marker-pdf（如 PDF 是扫描版需额外安装）
- Ollama 需运行在 localhost:11434（配置在 config.json）
- 离线词典无法覆盖所有生僻词，支持手动补充 dictionary.json