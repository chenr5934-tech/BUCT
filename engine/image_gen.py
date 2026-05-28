"""
诗境 — 图像生成引擎
对接火山引擎 Seedream 生成水墨风画面，不可用时降级为算法水墨画
"""
import subprocess
import sys
import json
import time
import glob
from pathlib import Path

from prompts.templates import build_image_prompt, build_image_negative
from engine.ink_painter import InkPainter


# Seedream 脚本路径
SEEDREAM_SCRIPT = (
    Path.home()
    / ".claude/skills/volcengine-gen/scripts/generate_image.py"
)


class ImageGenEngine:
    """图像生成引擎"""

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self._available = None

    # ---------------------------------------------------------------
    #  公开接口
    # ---------------------------------------------------------------

    def status(self) -> dict:
        return {
            "available": self._check_available(),
            "script": str(SEEDREAM_SCRIPT),
        }

    def generate(
        self,
        visual_desc: str,
        session_id: str,
        size: str = "1024x1024",
        force_fallback: bool = False,
    ) -> dict:
        """生成水墨风图像"""
        filename = f"painting_{session_id}.jpg"
        filepath = self.output_dir / filename

        prompt = build_image_prompt(visual_desc)

        if not force_fallback and self._check_available():
            try:
                return self._generate_with_seedream(prompt, size, session_id)
            except Exception:
                pass  # 降级

        return self._generate_fallback(visual_desc, session_id, filepath)

    # ---------------------------------------------------------------
    #  火山引擎 Seedream
    # ---------------------------------------------------------------

    def _check_available(self) -> bool:
        # 环境变量禁用云端 API
        import os
        if os.environ.get("DISABLE_SEEDREAM", "").lower() in ("1", "true", "yes"):
            return False
        if self._available is not None and not self._available:
            self._available = None
        if self._available is not None:
            return self._available
        if not SEEDREAM_SCRIPT.exists():
            self._available = False
            return False
        # 检查配置文件
        config_path = Path.home() / ".volcengine/config.json"
        if not config_path.exists():
            self._available = False
            return False
        try:
            cfg = json.loads(config_path.read_text())
            if not cfg.get("api_key"):
                self._available = False
                return False
        except Exception:
            self._available = False
            return False
        self._available = True
        return True

    def _generate_with_seedream(
        self, prompt: str, size: str, session_id: str
    ) -> dict:
        """调用 Seedream 生成图像"""
        result = subprocess.run(
            [
                sys.executable,
                str(SEEDREAM_SCRIPT),
                "--prompt", prompt,
                "--size", size,
                "--num-images", "1",
                "--watermark", "false",
                "--output-dir", str(self.output_dir),
            ],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(self.output_dir),
        )

        # 解析输出
        for line in result.stdout.strip().split("\n"):
            try:
                data = json.loads(line)
                if data.get("success") and data.get("files"):
                    src = Path(data["files"][0])
                    # 重命名为 session 文件名
                    target = self.output_dir / f"painting_{session_id}.jpg"
                    if src != target and src.exists():
                        src.replace(target)
                    return {
                        "filename": target.name,
                        "width": self._parse_size(size)[0],
                        "height": self._parse_size(size)[1],
                    }
            except json.JSONDecodeError:
                continue

        raise RuntimeError(f"Seedream 未返回有效结果: {result.stderr}")

    # ---------------------------------------------------------------
    #  降级：算法水墨画生成（零成本，即时出图）
    # ---------------------------------------------------------------

    def _generate_fallback(
        self, visual_desc: str, session_id: str, filepath: Path
    ) -> dict:
        """根据 LLM 视觉描述，程序化绘制水墨画"""
        w, h = 1024, 1024
        painter = InkPainter(seed=session_id + visual_desc)
        img = painter.paint(visual_desc, width=w, height=h)

        filepath.parent.mkdir(parents=True, exist_ok=True)
        img.save(filepath, "JPEG", quality=92)

        return {"filename": filepath.name, "width": w, "height": h}

    @staticmethod
    def _parse_size(size: str) -> tuple[int, int]:
        try:
            w, h = size.split("x")
            return int(w), int(h)
        except Exception:
            return 1024, 1024
