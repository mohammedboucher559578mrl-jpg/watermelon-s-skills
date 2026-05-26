#!/usr/bin/env python3
"""词典查询"""
import json, os

DICT_PATH = os.path.join(os.path.dirname(__file__), '..', 'dictionary.json')

def load_dict():
    if os.path.exists(DICT_PATH):
        with open(DICT_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def lookup_word(word):
    d = load_dict()
    # 精确匹配
    if word.lower() in d:
        return {**d[word.lower()], "word": word}
    if word in d:
        return {**d[word], "word": word}
    return None

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        result = lookup_word(sys.argv[1])
        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("未找到")
