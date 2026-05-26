#!/usr/bin/env python3
"""
VocabularyHunter — 英文文献生词猎人
功能：PDF生词提取 → 分词/词组检测 → [LLM预筛] → 词典查询 → 双语生词表 → 间隔复习
支持三种模式：fast（跳过确认）/ batch（批量标记）/ normal（完整流程）
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(__file__))

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich import print as rprint
from scripts.extract_pdf import extract_text_from_pdf
from scripts.tokenizer import tokenize_and_phrase
from scripts.prescreen import prescreen_words
from scripts.dictionary_lookup import lookup_word
from scripts.word_bank import WordBank
from scripts.review_engine import ReviewEngine
from scripts.llm_engine import get_provider

console = Console()

DEFAULT_CONFIG = os.path.join(os.path.dirname(__file__), 'config.json')


def load_cfg():
    if os.path.exists(DEFAULT_CONFIG):
        with open(DEFAULT_CONFIG, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"mode": "fast", "llm_provider": "none", "batch_size": 50}


def print_banner():
    banner = """
[bold cyan]VocabularyHunter[/bold cyan] — 英文文献生词猎人
[dim]PDF → 生词提取 → 智能筛选 → 双语生词表 → 间隔复习[/dim]
    """
    console.print(banner)


def select_pdf():
    input_dir = os.path.join(os.path.dirname(__file__), 'input')
    pdfs = [f for f in os.listdir(input_dir) if f.lower().endswith('.pdf')]

    if not pdfs:
        console.print("[yellow]input/ 文件夹中没有PDF文件[/yellow]")
        console.print("[dim]请将PDF文件放入 input/ 文件夹[/dim]")
        return None

    console.print("\n[bold]找到以下PDF文件：[/bold]")
    for i, p in enumerate(pdfs, 1):
        console.print(f"  [{i}] {p}")

    if len(pdfs) == 1:
        choice = 1
    else:
        choice = Prompt.ask("\n选择文件编号", default="1")
        try:
            choice = int(choice)
        except:
            choice = 1

    return os.path.join(input_dir, pdfs[choice - 1])


def mode_batch(wb, candidates, text, paper_name):
    """批量确认模式：每批50词，逐个确认，可 a 跳过剩余"""
    unknown_words = []
    batch_size = 50

    for i in range(0, len(candidates), batch_size):
        batch = candidates[i:i + batch_size]
        start_idx = i + 1

        console.print(f"\n--- 第 {start_idx}-{min(start_idx + len(batch) - 1, len(candidates))} 词（共 {len(candidates)} 词）---")

        all_known_confirmed = False

        for j, word in enumerate(batch, start_idx):
            word_type = "词组" if " " in word else "单词"
            star = wb.calculate_star(word)
            stars = "★" * star + "☆" * (5 - star)

            panel = Panel(
                f"[bold yellow]{word}[/bold yellow] ({word_type})  {stars}\n"
                f"[dim]输入: y=认识 n=不认识 回车=跳过 a=剩余全认识 q=退出[/dim]",
                title=f"[{j}/{len(candidates)}]",
                border_style="blue"
            )
            console.print(panel)

            sentences = wb.get_sentence_examples(word, text)[:1]
            if sentences:
                console.print(f"  [dim]例句: ...{sentences[0]}...[/dim]")

            if all_known_confirmed:
                answer = "y"
            else:
                answer = Prompt.ask(" ", default="", choices=["y", "n", "q", "a", ""])

            if answer == "q":
                console.print("\n[yellow]退出确认模式[/yellow]")
                return unknown_words
            elif answer == "a":
                console.print(f"  [green]✓ 剩余 {len(batch) - (j - start_idx)} 词标记为认识[/green]")
                all_known_confirmed = True
            elif answer == "y":
                wb.mark_known(word, paper_name)
                console.print(f"  [green]✓ 认识[/green]")
            elif answer == "n" or answer == "":
                if answer == "":
                    console.print(f"  [yellow]→ 不确定，默认不认识[/yellow]")
                unknown_words.append(word)

        if i + batch_size < len(candidates) and Confirm.ask("\n继续下一批？", default=True):
            continue
        else:
            break

    return unknown_words


def mode_normal(wb, candidates, text, paper_name):
    """完整确认模式：每批30词，逐个确认，同 batch 但无 a 快捷键"""
    unknown_words = []
    batch_size = 30

    for i in range(0, len(candidates), batch_size):
        batch = candidates[i:i + batch_size]
        start_idx = i + 1

        console.print(f"\n--- 第 {start_idx}-{min(start_idx + len(batch) - 1, len(candidates))} 词（共 {len(candidates)} 词）---")

        for j, word in enumerate(batch, start_idx):
            word_type = "词组" if " " in word else "单词"
            star = wb.calculate_star(word)
            stars = "★" * star + "☆" * (5 - star)

            panel = Panel(
                f"[bold yellow]{word}[/bold yellow] ({word_type})  {stars}\n"
                f"[dim]输入: y=认识 n=不认识 回车=跳过[/dim]",
                title=f"[{j}/{len(candidates)}]",
                border_style="blue"
            )
            console.print(panel)

            sentences = wb.get_sentence_examples(word, text)[:1]
            if sentences:
                console.print(f"  [dim]例句: ...{sentences[0]}...[/dim]")

            answer = Prompt.ask(" ", default="", choices=["y", "n", "q", ""])

            if answer == "q":
                console.print("\n[yellow]退出确认模式[/yellow]")
                return unknown_words
            elif answer == "y":
                wb.mark_known(word, paper_name)
                console.print(f"  [green]✓ 认识[/green]")
            elif answer == "n" or answer == "":
                if answer == "":
                    console.print(f"  [yellow]→ 不确定，默认不认识[/yellow]")
                unknown_words.append(word)

        if i + batch_size < len(candidates) and Confirm.ask("\n继续下一批？", default=True):
            continue
        else:
            break

    return unknown_words


def lookup_words(words):
    """词典查询，返回 detail 列表"""
    results = []
    for word in words:
        detail = lookup_word(word)
        if detail:
            results.append(detail)
        else:
            results.append({
                "word": word,
                "kk": "/?/",
                "zh": "（未找到释义，请手动补充）",
                "en": "(definition not found)",
                "pos": "?"
            })
    return results


def save_vocab_table(paper_name, word_details, wb):
    """生成 Markdown 生词表"""
    output_dir = os.path.join(os.path.dirname(__file__), 'output')
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"vocab_{paper_name}_unknown.md")

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(f"# 生词表：{paper_name}\n\n")
        f.write(f"## 词汇（按原文顺序排列）\n\n")

        for detail in word_details:
            star = wb.calculate_star(detail['word'])
            stars = "★" * star + "☆" * (5 - star)
            f.write(f"### {stars} {detail['word']}\n")
            f.write(f"- **KK音标**: {detail['kk']}\n")
            f.write(f"- **词性**: {detail.get('pos', 'n')}\n")
            f.write(f"- **中文释义**: {detail['zh']}\n")
            f.write(f"- **英文释义**: {detail['en']}\n")
            f.write(f"- **来源**: {paper_name}\n")
            f.write("---\n\n")

    return output_path


def main():
    parser = argparse.ArgumentParser(description="VocabularyHunter")
    parser.add_argument("--mode", choices=["fast", "batch", "normal"], default=None,
                        help="工作模式: fast=跳过确认 batch=批量确认 normal=完整确认")
    parser.add_argument("--llm", choices=["ollama", "openai", "anthropic", "none"], default=None,
                        help="LLM Provider")
    args, _ = parser.parse_known_args()

    cfg = load_cfg()
    mode = args.mode or cfg.get("mode", "fast")
    llm_name = args.llm or cfg.get("llm_provider", "none")

    print_banner()
    console.print(f"[dim]模式: {mode} | LLM: {llm_name}[/dim]\n")

    wb = WordBank()
    pending = wb.get_pending_review()
    if pending:
        console.print(f"\n[bold red]⚠ 待复习词汇: {len(pending)} 个[/bold red]")
        if Confirm.ask("是否先进入复习模式？", default=True):
            ReviewEngine(wb).run_review_loop()

    pdf_path = select_pdf()
    if not pdf_path:
        return

    paper_name = os.path.splitext(os.path.basename(pdf_path))[0]
    console.print(f"\n[green]选中:[/green] {paper_name}")

    # 步骤1：提取文本
    console.print("\n[bold cyan]▶ 步骤1：提取PDF文本...[/bold cyan]")
    try:
        text = extract_text_from_pdf(pdf_path)
        console.print(f"  提取字符数: {len(text):,}")
    except Exception as e:
        console.print(f"[red]PDF提取失败: {e}[/red]")
        return

    # 步骤2：分词 + 词组检测
    console.print("\n[bold cyan]▶ 步骤2：分词与词组检测...[/bold cyan]")
    try:
        tokens = tokenize_and_phrase(text)
        console.print(f"  候选词/词组数: {len(tokens)}")
    except Exception as e:
        console.print(f"[red]分词失败: {e}[/red]")
        return

    # 步骤3：AI/LLM 预筛
    console.print("\n[bold cyan]▶ 步骤3：智能预筛...[/bold cyan]")
    llm_provider = None
    if llm_name != "none":
        try:
            llm_provider = get_provider(llm_name)
            console.print(f"  使用 LLM: {llm_name}")
        except Exception as e:
            console.print(f"  [yellow]LLM 初始化失败，使用规则判断: {e}[/yellow]")

    try:
        candidates = prescreen_words(tokens, wb, paper_name, llm_provider)
        console.print(f"  陌生候选词数: {len(candidates)}")
    except Exception as e:
        console.print(f"[red]预筛失败: {e}[/red]")
        candidates = tokens[:100]

    if not candidates:
        console.print("\n[green]✅ 所有词汇均已认识，无需处理！[/green]")
        return

    # 步骤4（条件执行）：交互确认
    if mode == "fast":
        console.print("\n[bold cyan]▶ 步骤4：跳过确认，直接进入词典查询[/bold cyan]")
        unknown_words = candidates
    else:
        console.print("\n[bold cyan]▶ 步骤4：交互确认（认识/不认识）[/bold cyan]")
        if mode == "batch":
            unknown_words = mode_batch(wb, candidates, text, paper_name)
        else:
            unknown_words = mode_normal(wb, candidates, text, paper_name)

    if not unknown_words:
        console.print("\n[green]✅ 所有候选词均已认识！[/green]")
        return

    # 步骤5：词典查询
    console.print(f"\n[bold cyan]▶ 步骤5：词典查询（{len(unknown_words)} 词）...[/bold cyan]")
    word_details = lookup_words(unknown_words)

    # 步骤6：更新词频库
    for word in unknown_words:
        wb.add_word(word, paper_name)

    # 步骤7：生成生词表
    output_path = save_vocab_table(paper_name, word_details, wb)
    console.print(f"\n[green]✅ 生词表已保存:[/green] {output_path}")

    # 步骤8：复习
    if Confirm.ask("\n是否立即进入复习模式？", default=True):
        ReviewEngine(wb).run_review_loop()


if __name__ == "__main__":
    main()