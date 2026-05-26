#!/usr/bin/env python3
"""LLM 引擎抽象层 — 支持多 provider 插拔"""
import json, os, urllib.request, urllib.error
from abc import ABC, abstractmethod

DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(__file__), '..', 'config.json')


def load_config():
    if os.path.exists(DEFAULT_CONFIG_PATH):
        with open(DEFAULT_CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


class LLMProvider(ABC):
    @abstractmethod
    def is_known_word(self, word, context="") -> bool:
        """判断某词是否已知（认识）"""

    @abstractmethod
    def batch_judge(self, words, context="") -> list[bool]:
        """批量判断词列表，返回 [is_known] 列表"""


# ──────────────────────────────────────────────────────────────────────────────
# Mock Provider — 基于规则的离线判断，无需任何 API
# ──────────────────────────────────────────────────────────────────────────────

class MockProvider(LLMProvider):
    """基于词典覆盖率 + 全局频率的规则判断，零外部依赖"""

    def __init__(self):
        from scripts.word_bank import WordBank
        from scripts.dictionary_lookup import load_dict
        self.wb = WordBank()
        self.dict_words = load_dict()
        self.known = self.wb.get_known_words()

    def is_known_word(self, word, context="") -> bool:
        key = word.lower()
        if key in self.known:
            return True
        info = self.wb.get_word_info(word)
        freq = info.get("freq", 0)
        # 跨论文出现≥3次，认为是核心词，默认认识
        if freq >= 3:
            return True
        return False

    def batch_judge(self, words, context="") -> list[bool]:
        return [self.is_known_word(w) for w in words]


# ──────────────────────────────────────────────────────────────────────────────
# Ollama Provider
# ──────────────────────────────────────────────────────────────────────────────

class OllamaProvider(LLMProvider):
    def __init__(self, url=None, model=None):
        config = load_config()
        self.url = url or config.get("ollama_url", "http://localhost:11434")
        self.model = model or config.get("ollama_model", "qwen2.5")

    def _call(self, prompt, timeout=60):
        payload = {"model": self.model, "prompt": prompt, "stream": False}
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.url + "/api/generate",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())["response"].strip()
        except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, KeyError):
            return ""

    def is_known_word(self, word, context="") -> bool:
        prompt = (
            f"判断下这个词是否是一个英语学习者应该掌握的通用学术词汇（不是生词）。"
            f"只回答 YES 或 NO。\n\n词: {word}"
        )
        resp = self._call(prompt).upper()
        return "YES" in resp

    def batch_judge(self, words, context="") -> list[bool]:
        word_list = ", ".join(words[:50])
        prompt = (
            f"对于以下词汇列表，判断每个词是否是一个英语学习者已掌握的基础词汇。"
            f"对于每个词只回答 YES（认识）或 NO（不认识），格式：词:YES/NO\n\n{word_list}"
        )
        resp = self._call(prompt)
        results = []
        for w in words[:50]:
            key = w.lower() + ":"
            found = False
            for line in resp.split("\n"):
                if line.lower().startswith(key):
                    results.append("YES" in line.upper().split(":")[-1].strip())
                    found = True
                    break
            if not found:
                results.append(False)
        return results


# ──────────────────────────────────────────────────────────────────────────────
# OpenAI Provider
# ──────────────────────────────────────────────────────────────────────────────

class OpenAIProvider(LLMProvider):
    def __init__(self, api_key=None, model=None):
        config = load_config()
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY") or config.get("openai_api_key", "")
        self.model = model or config.get("openai_model", "gpt-4o-mini")

    def _call(self, messages, timeout=60):
        import urllib.request
        payload = {"model": self.model, "messages": messages}
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())["choices"][0]["message"]["content"]
        except Exception:
            return ""

    def is_known_word(self, word, context="") -> bool:
        messages = [
            {"role": "user", "content": (
                f"判断下这个词是否是英语学习者已掌握的基础词汇，不是生词。只回答 YES 或 NO。\n词: {word}"
            )}
        ]
        resp = self._call(messages).upper()
        return "YES" in resp

    def batch_judge(self, words, context="") -> list[bool]:
        word_list = ", ".join(words[:50])
        messages = [
            {"role": "user", "content": (
                f"对于以下词汇列表，对每个词只回答 YES（认识）或 NO（不认识）：\n{word_list}"
            )}
        ]
        resp = self._call(messages)
        results = []
        for w in words[:50]:
            key = w.lower() + ":"
            found = False
            for line in resp.split("\n"):
                if line.lower().startswith(key):
                    results.append("YES" in line.upper().split(":")[-1].strip())
                    found = True
                    break
            if not found:
                results.append(False)
        return results


# ──────────────────────────────────────────────────────────────────────────────
# Anthropic Provider
# ──────────────────────────────────────────────────────────────────────────────

class AnthropicProvider(LLMProvider):
    def __init__(self, api_key=None, model=None):
        config = load_config()
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY") or config.get("anthropic_api_key", "")
        self.model = model or config.get("anthropic_model", "claude-sonnet-4-6")

    def _call(self, messages, timeout=60):
        import urllib.request
        payload = {"model": self.model, "messages": messages, "max_tokens": 512}
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=data,
            headers={
                "Content-Type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01"
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())["content"][0]["text"]
        except Exception:
            return ""

    def is_known_word(self, word, context="") -> bool:
        messages = [
            {"role": "user", "content": (
                f"判断下这个词是否是英语学习者已掌握的基础词汇，不是生词。只回答 YES 或 NO。\n词: {word}"
            )}
        ]
        resp = self._call(messages).upper()
        return "YES" in resp

    def batch_judge(self, words, context="") -> list[bool]:
        word_list = ", ".join(words[:50])
        messages = [
            {"role": "user", "content": (
                f"对于以下词汇列表，对每个词只回答 YES（认识）或 NO（不认识）：\n{word_list}"
            )}
        ]
        resp = self._call(messages)
        results = []
        for w in words[:50]:
            key = w.lower() + ":"
            found = False
            for line in resp.split("\n"):
                if line.lower().startswith(key):
                    results.append("YES" in line.upper().split(":")[-1].strip())
                    found = True
                    break
            if not found:
                results.append(False)
        return results


# ──────────────────────────────────────────────────────────────────────────────
# Provider 工厂
# ──────────────────────────────────────────────────────────────────────────────

def get_provider(provider_name=None, config_path=None) -> LLMProvider:
    if provider_name is None:
        cfg = load_config() if config_path is None else json.load(open(config_path))
        provider_name = cfg.get("llm_provider", "none")

    providers = {
        "ollama": OllamaProvider,
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "none": MockProvider,
        "mock": MockProvider,
    }
    cls = providers.get(provider_name, MockProvider)
    return cls()