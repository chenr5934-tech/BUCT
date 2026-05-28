"""
诗境 — 诗词引擎
调用本地 Ollama LLM 生成古诗，不可用时自动降级
"""
import json
import re
import requests
from prompts.templates import (
    POEM_SYSTEM_PROMPT,
    build_poem_prompt,
    FALLBACK_DATA,
    get_fallback,
)


class PoemEngine:
    """诗词生成引擎"""

    def __init__(self, ollama_url: str = "http://127.0.0.1:11434"):
        self.ollama_url = ollama_url
        self._available = None
        self._model = None

    # ---------------------------------------------------------------
    #  公开接口
    # ---------------------------------------------------------------

    def status(self) -> dict:
        """返回引擎状态"""
        return {
            "available": self._check_available(),
            "model": self._model,
            "fallback_count": len(FALLBACK_DATA),
        }

    def generate(self, mood: str, fusion: list[str] | None = None,
                 style: str = "auto", force_fallback: bool = False) -> dict:
        """
        生成诗词
        """
        # 1. 尝试调用 LLM（除非手动降级）
        if not force_fallback and self._check_available():
            try:
                return self._generate_with_llm(mood, fusion, style)
            except Exception:
                pass  # 降级

        # 2. 降级：使用预设数据
        return self._generate_with_fallback(mood, fusion)

    # ---------------------------------------------------------------
    #  LLM 调用
    # ---------------------------------------------------------------

    def _check_available(self) -> bool:
        """检查 Ollama 是否可用（失败后允许重试）"""
        if self._available is not None and not self._available:
            # 之前失败过，允许重试（Ollama 可能刚启动）
            self._available = None
        if self._available is not None and self._available:
            return True
        try:
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=3)
            if resp.status_code == 200:
                models = [m["name"] for m in resp.json().get("models", [])]
                # 优先选中文能力强的纯文本模型（跳过 VL 多模态模型）
                preferred = ["qwen2.5", "qwen2", "deepseek", "minicpm", "qwen", "llama"]
                for p in preferred:
                    for m in models:
                        if p in m.lower() and "-vl" not in m.lower():
                            self._model = m
                            self._available = True
                            return True
                if models:
                    self._model = models[0]
                    self._available = True
                    return True
        except Exception:
            pass
        self._available = False
        return False

    def _generate_with_llm(self, mood: str, fusion: list[str] | None,
                           style: str = "auto") -> dict:
        """调用 Ollama 生成"""
        user_prompt = build_poem_prompt(mood, fusion, style)
        payload = {
            "model": self._model,
            "system": POEM_SYSTEM_PROMPT,
            "prompt": user_prompt,
            "stream": False,
            "options": {"temperature": 0.8, "num_predict": 1024},
        }
        resp = requests.post(
            f"{self.ollama_url}/api/generate",
            json=payload,
            timeout=60,
        )
        resp.raise_for_status()
        raw = resp.json().get("response", "")

        # 解析 JSON（可能被 markdown 代码块包裹）
        json_str = raw
        m = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
        if m:
            json_str = m.group(1)
        result = json.loads(json_str.strip())

        result["fallback"] = False
        return result

    # ---------------------------------------------------------------
    #  降级
    # ---------------------------------------------------------------

    def _generate_with_fallback(self, mood: str, fusion: list[str] | None) -> dict:
        """使用预设数据"""
        data = get_fallback(mood).copy()
        data["fallback"] = True

        # 如果有 fusion 意象，标记
        if fusion:
            data["title"] = f"{data['title']}（融合：{'·'.join(fusion)}）"
        return data
