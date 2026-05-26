#!/usr/bin/env python3
"""复习引擎 — 记忆锚点 + FSRS"""
import os, sys
from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from scripts.dictionary_lookup import lookup_word
from scripts.word_bank import WordBank

class ReviewEngine:
    ANCHOR_SIZE = 10  # 每10词=1记忆锚点
    
    def __init__(self, wordbank=None):
        self.wb = wordbank or WordBank()
        self.console = Console()
    
    def run_review_loop(self):
        queue = self.wb.get_pending_review()
        if not queue:
            self.console.print("[yellow]复习队列为空[/yellow]")
            return
        
        queue = sorted(queue, key=lambda x: x.get("star", 1), reverse=True)
        total = len(queue)
        completed = 0
        
        self.console.print(f"\n[bold cyan]复习模式 | 待复习: {total} 词 | 每{self.ANCHOR_SIZE}词=1锚点[/bold cyan]")
        self.console.print("[dim]空格=显示答案 d=已掌握 s=仍陌生 q=退出[/dim]\n")
        
        for i, item in enumerate(queue):
            word = item["word"]
            star = item.get("star", 1)
            stars = "★" * star + "☆" * (5 - star)
            
            anchor_num = i // self.ANCHOR_SIZE + 1
            total_anchors = (total + self.ANCHOR_SIZE - 1) // self.ANCHOR_SIZE
            filled = (completed % self.ANCHOR_SIZE)
            bar = "■" * filled + "□" * (self.ANCHOR_SIZE - filled)
            
            self.console.print(f"[dim][{bar}] 锚点 {anchor_num}/{total_anchors} | {i+1}/{total}[/dim]")
            
            self.console.print(Panel(
                f"[bold yellow]{word}[/bold yellow] {stars}",
                title="生词",
                border_style="cyan"
            ))
            
            detail = lookup_word(word)
            if not detail:
                self.console.print(f"[yellow]（词典中未找到此词）[/yellow]")
            
            answer = Prompt.ask(" ", default="", choices=["d", "s", "q", ""])
            
            if answer == "q":
                break
            
            if detail:
                self.console.print(f"\n[green]答案:[/green]")
                self.console.print(f"  单词: {word}")
                self.console.print(f"  音标: {detail.get('kk','')}")
                self.console.print(f"  词性: {detail.get('pos','')}")
                self.console.print(f"  中文: {detail.get('zh','')}")
                self.console.print(f"  英文: {detail.get('en','')}")
            else:
                self.console.print(f"\n[yellow]（词典中未找到此词）[/yellow]")
            
            if answer == "" or answer == "s":
                self.wb.update_review_result(word, correct=False)
                self.console.print(f"  [red]✗ 仍陌生[/red]")
            else:
                self.wb.update_review_result(word, correct=True)
                self.wb.remove_from_review(word)
                self.console.print(f"  [green]✓ 已掌握，从队列移除[/green]")
                completed += 1
            
            self.console.print()
        
        if completed >= self.ANCHOR_SIZE:
            anchor_count = completed // self.ANCHOR_SIZE
            self.console.print(f"\n[bold green]🎯 已完成 {anchor_count} 个记忆锚点！共掌握 {completed}/{total} 词[/bold green]")
        else:
            self.console.print(f"\n[bold]复习结束 | 掌握 {completed}/{total} 词[/bold]")
