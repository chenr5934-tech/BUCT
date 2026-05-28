"""
诗境 — 语音合成引擎
基于 edge-tts（微软免费 TTS）
"""
import asyncio
from pathlib import Path


class TTSEngine:
    """语音合成引擎"""

    # 中文语音角色
    VOICE_FEMALE = "zh-CN-XiaoxiaoNeural"   # 女声 - 温柔
    VOICE_MALE = "zh-CN-YunxiNeural"        # 男声 - 沉稳
    VOICE_POEM = "zh-CN-XiaoxiaoNeural"     # 古诗用女声

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self._available = None

    # ---------------------------------------------------------------
    #  公开接口
    # ---------------------------------------------------------------

    def status(self) -> dict:
        return {"available": self._check_available(), "voice": self.VOICE_POEM}

    def synthesize(self, text: str, session_id: str, voice: str | None = None) -> dict:
        """
        合成语音

        Returns:
            {"filename": "xxx.mp3"}
        """
        voice = voice or self.VOICE_POEM
        filename = f"poem_{session_id}.mp3"
        filepath = self.output_dir / filename

        if self._check_available():
            try:
                asyncio.run(self._synthesize_async(text, voice, filepath))
            except Exception:
                self._write_silent(filepath)
        else:
            self._write_silent(filepath)

        return {"filename": filename}

    # ---------------------------------------------------------------
    #  edge-tts
    # ---------------------------------------------------------------

    def _check_available(self) -> bool:
        if self._available is not None:
            return self._available
        try:
            import edge_tts  # noqa: F401
            self._available = True
        except ImportError:
            self._available = False
        return self._available

    async def _synthesize_async(self, text: str, voice: str, filepath: Path):
        import edge_tts
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(filepath))

    # ---------------------------------------------------------------
    #  降级：生成静音占位文件
    # ---------------------------------------------------------------

    def _write_silent(self, filepath: Path):
        """写一个最小的有效 MP3（静音）"""
        # 最小 MP3 帧：静音
        silent_mp3 = (
            b"\xff\xfb\x90\x00\x00\x00\x00\x00\x00\x00\x00\x00"
            b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
            b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
            b"\x00\x00\x00\x00"
        )
        filepath.write_bytes(silent_mp3)
