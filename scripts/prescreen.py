#!/usr/bin/env python3
"""AI预筛 — 过滤已知词，按重要度排序，支持多 LLM Provider"""
import json, os

def prescreen_words(tokens, wordbank, paper_name, llm_provider=None):
    """过滤已知词，词典词优先返回"""
    known = wordbank.get_known_words()
    candidates = [t for t in tokens if t.lower() not in known and t not in known]

    # 按词典分组
    dict_path = wordbank.dict_path
    dictionary = {}
    if os.path.exists(dict_path):
        with open(dict_path, 'r', encoding='utf-8') as f:
            dictionary = json.load(f)

    in_dict, not_in_dict = [], []
    for w in candidates:
        if w.lower() in dictionary or w in dictionary:
            in_dict.append(w)
        else:
            not_in_dict.append(w)

    # 如果配置了 LLM Provider，做额外智能筛选
    if llm_provider is not None:
        try:
            results = llm_provider.batch_judge(not_in_dict)
            filtered = [w for w, known_flag in zip(not_in_dict, results) if not known_flag]
            not_in_dict = filtered
        except Exception:
            pass  # LLM 失败时保守保留所有候选词

    return in_dict + not_in_dict