#!/usr/bin/env python3
"""全局词频库管理"""
import json, os
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
GLOBAL_FREQ_PATH = os.path.join(DATA_DIR, 'global_word_freq.json')
REVIEW_QUEUE_PATH = os.path.join(DATA_DIR, 'review_queue.json')
KNOWN_PATH = os.path.join(DATA_DIR, 'known_words.json')
DICT_PATH = os.path.join(os.path.dirname(__file__), '..', 'dictionary.json')

class WordBank:
    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.global_freq = self._load_json(GLOBAL_FREQ_PATH, {})
        self.review_queue = self._load_json(REVIEW_QUEUE_PATH, [])
        self.known = self._load_json(KNOWN_PATH, [])
        self.dict_path = DICT_PATH
    
    def _load_json(self, path, default):
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return default
    
    def _save_json(self, path, data):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def get_known_words(self):
        return set(self.known)
    
    def mark_known(self, word, paper_name):
        if word.lower() not in self.known:
            self.known.append(word.lower())
            self._save_json(KNOWN_PATH, self.known)
    
    def add_word(self, word, paper_name):
        key = word.lower()
        if key not in self.global_freq:
            self.global_freq[key] = {
                "freq": 0,
                "papers": [],
                "star": 1,
                "added": datetime.now().strftime("%Y-%m-%d"),
                "last_seen": "",
                "review_count": 0,
                "correct_count": 0,
            }
        
        info = self.global_freq[key]
        info["freq"] += 1
        if paper_name not in info["papers"]:
            info["papers"].append(paper_name)
        info["last_seen"] = datetime.now().strftime("%Y-%m-%d")
        self.global_freq[key]["star"] = self.calculate_star(word)
        
        self._save_json(GLOBAL_FREQ_PATH, self.global_freq)
        
        # 加入复习队列
        if word not in [w["word"] for w in self.review_queue]:
            self.review_queue.append({
                "word": word,
                "paper": paper_name,
                "added": datetime.now().strftime("%Y-%m-%d"),
                "star": info["star"],
                "last_reviewed": None,
            })
            self._save_json(REVIEW_QUEUE_PATH, self.review_queue)
    
    def calculate_star(self, word):
        key = word.lower()
        info = self.global_freq.get(key, {})
        freq = info.get("freq", 0)
        papers = info.get("papers", [])
        review_count = info.get("review_count", 0)
        correct_count = info.get("correct_count", 0)

        # 基于频率和出现论文数的基础星级
        if freq >= 10 or len(papers) >= 5:
            base = 5
        elif freq >= 7 or len(papers) >= 3:
            base = 4
        elif freq >= 4:
            base = 3
        elif freq >= 2:
            base = 2
        else:
            base = 1

        # 复习历史惩罚：频繁回顾但正确率低 → 降星
        if review_count >= 3:
            accuracy = correct_count / review_count if review_count > 0 else 0
            if accuracy < 0.5:
                base = max(1, base - 1)
        if review_count >= 6 and correct_count == 0:
            base = 1  # 始终记不住的词保持基础级

        return base
    
    def get_pending_review(self):
        return self.review_queue
    
    def get_word_info(self, word):
        key = word.lower()
        return self.global_freq.get(key, {})
    
    def get_sentence_examples(self, word, full_text):
        """获取词在原文中的例句"""
        import re
        sentences = re.split(r'[.!?]+', full_text)
        examples = []
        w = word.lower()
        for sent in sentences:
            if w in sent.lower():
                sent = sent.strip()
                if len(sent) > 20:
                    examples.append(sent[:200])
        return examples
    
    def update_review_result(self, word, correct):
        """更新复习结果：correct=True认识，False=不认识"""
        key = word.lower()
        if key in self.global_freq:
            info = self.global_freq[key]
            info["review_count"] = info.get("review_count", 0) + 1
            if correct:
                info["correct_count"] = info.get("correct_count", 0) + 1
            info["star"] = self.calculate_star(word)
            self._save_json(GLOBAL_FREQ_PATH, self.global_freq)
        
        # 更新复习队列中的记录
        for item in self.review_queue:
            if item["word"].lower() == key:
                item["last_reviewed"] = datetime.now().strftime("%Y-%m-%d")
                item["star"] = self.global_freq.get(key, {}).get("star", 1)
                break
        self._save_json(REVIEW_QUEUE_PATH, self.review_queue)
    
    def remove_from_review(self, word):
        """从复习队列中移除（已掌握）"""
        self.review_queue = [w for w in self.review_queue if w["word"].lower() != word.lower()]
        self._save_json(REVIEW_QUEUE_PATH, self.review_queue)
