"""
诗境 — 算法水墨画生成器
零成本、即时出图、每次不同。根据 LLM 生成的视觉描述程序化绘制。
"""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


class InkPainter:
    """算法水墨画引擎"""

    # ── 水墨色板 ──
    PAPER = (248, 244, 235)       # 宣纸底
    INK_DARK = (30, 25, 18)       # 浓墨
    INK_MID = (60, 50, 38)        # 中墨
    INK_LIGHT = (110, 100, 85)    # 淡墨
    INK_FAINT = (170, 162, 148)   # 极淡
    INK_FAINTEST = (200, 195, 185) # 若有若无
    SEAL_RED = (195, 55, 45)      # 印章朱砂
    WHITE = (252, 250, 245)       # 留白

    def __init__(self, seed: str = ""):
        self.seed = seed
        self.rng = random.Random(hash(seed) if seed else None)

    # ── 主入口 ──
    def paint(self, visual_desc: str, width: int = 1024, height: int = 1024) -> Image.Image:
        """根据视觉描述生成水墨画"""
        self.w, self.h = width, height
        self.img = Image.new("RGB", (width, height), self.PAPER)
        self.draw = ImageDraw.Draw(self.img)

        # 解析场景元素
        elements = self._parse_description(visual_desc)

        # 逐层绘制（远 → 近）
        self._draw_sky(elements)
        self._draw_mist_layer(0.3)
        self._draw_far_mountains(elements)
        self._draw_mist_layer(0.5)
        self._draw_sun_or_moon(elements)
        self._draw_mid_mountains(elements)
        self._draw_water(elements)
        self._draw_near_elements(elements)

        # 合成层
        self.img = self._apply_paper_texture(self.img)
        self.img = self._add_vignette(self.img)

        # 题诗与印章
        self._draw_calligraphy(elements.get("visual_desc", visual_desc))
        self._draw_seal()

        return self.img

    # ── 跨平台中文字体加载 ──
    @staticmethod
    def _load_cjk_font(size: int):
        paths = [
            "C:\\Windows\\Fonts\\simkai.ttf",
            "C:\\Windows\\Fonts\\msyh.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        ]
        for p in paths:
            try:
                return ImageFont.truetype(p, size)
            except (OSError, IOError):
                continue
        return ImageFont.load_default()

    # ── 场景解析 ──
    def _parse_description(self, desc: str) -> dict:
        """从视觉描述中提取场景元素"""
        els = {"visual_desc": desc}

        checks = {
            "has_moon": ["月", "明月", "圆月", "残月"],
            "has_sun": ["日", "夕阳", "落日", "日出", "斜阳", "余晖", "晚霞", "霞"],
            "has_mountains": ["山", "峰", "岭", "峦", "嶂", "壑"],
            "has_water": ["水", "江", "河", "湖", "海", "溪", "流", "波", "浪", "潭", "泉", "涧"],
            "has_boat": ["舟", "船", "帆", "舸", "艇", "筏"],
            "has_trees": ["树", "林", "松", "柳", "柏", "枫", "槐", "桑", "竹"],
            "has_mist": ["雾", "烟", "云", "霭", "岚", "氤氲", "朦胧", "蒙蒙"],
            "has_snow": ["雪", "白", "皑皑"],
            "has_rain": ["雨", "淅沥", "潇潇"],
            "has_birds": ["鸟", "雁", "鹤", "鸥", "鸦", "雀", "鹭"],
            "has_bridge": ["桥", "拱"],
            "has_pavilion": ["亭", "楼", "阁", "台", "榭", "轩", "寺", "庙"],
            "has_figure": ["人", "翁", "客", "士", "子", "女", "童", "僧", "道", "渔", "樵"],
            "has_path": ["路", "径", "道", "阶", "石径"],
            "has_plum": ["梅"],
            "has_lotus": ["荷", "莲"],
            "has_willow": ["柳"],
            "has_bamboo": ["竹"],
        }

        for key, keywords in checks.items():
            els[key] = any(kw in desc for kw in keywords)

        # 检测颜色氛围
        if any(w in desc for w in ["金", "暖", "黄", "橙"]):
            els["tone"] = "warm"
        elif any(w in desc for w in ["寒", "冷", "清", "寂", "孤"]):
            els["tone"] = "cool"
        else:
            els["tone"] = "neutral"

        # 检测时间
        if any(w in desc for w in ["夜", "晚", "暮", "昏"]):
            els["time"] = "night"
        elif any(w in desc for w in ["晨", "朝", "晓", "曙"]):
            els["time"] = "morning"
        else:
            els["time"] = "day"

        return els

    # ── 天空 ──
    def _draw_sky(self, els: dict):
        """水墨渐变天空"""
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        if els["time"] == "night":
            top = (25, 28, 45)
            bot = (60, 70, 90)
        elif els["time"] == "morning":
            top = (180, 175, 160)
            bot = (230, 225, 210)
        else:
            top = (200, 195, 180)
            bot = (240, 235, 220)

        sky_height = self.h // 3
        for y in range(sky_height):
            t = y / sky_height
            r = int(top[0] + (bot[0] - top[0]) * t)
            g = int(top[1] + (bot[1] - top[1]) * t)
            b = int(top[2] + (bot[2] - top[2]) * t)
            alpha = int(180 - 120 * t)
            d.line([(0, y), (self.w, y)], fill=(r, g, b, alpha))

        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    # ── 远山 ──
    def _draw_far_mountains(self, els: dict):
        if not els["has_mountains"]:
            return

        n_peaks = self.rng.randint(3, 6)
        base_y = int(self.h * 0.55)

        # 使用多层叠加制造水墨晕染效果
        for layer_alpha, layer_offset, color in [
            (40, -8, self.INK_FAINTEST),
            (80, 0, self.INK_FAINT),
            (120, 6, self.INK_LIGHT),
        ]:
            overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
            d = ImageDraw.Draw(overlay)

            points = [(0, base_y)]
            for i in range(n_peaks):
                cx = int(self.w * (i + 0.5) / n_peaks)
                peak_h = self.rng.randint(int(self.h * 0.15), int(self.h * 0.35))
                lx = int(self.w * i / n_peaks)
                rx = int(self.w * (i + 1) / n_peaks)

                # 山脊左侧（缓坡）
                for _ in range(3):
                    mx = lx + (cx - lx) * self.rng.uniform(0.3, 0.7)
                    my = base_y - peak_h * self.rng.uniform(0.4, 0.8)
                    points.append((int(mx), int(my + layer_offset)))
                points.append((cx, int(base_y - peak_h + layer_offset)))

                # 山脊右侧（陡坡）
                for _ in range(2):
                    mx = cx + (rx - cx) * self.rng.uniform(0.3, 0.7)
                    my = base_y - peak_h * self.rng.uniform(0.3, 0.6)
                    points.append((int(mx), int(my + layer_offset)))

            points.append((self.w, base_y))

            d.polygon(points, fill=(*color, layer_alpha))

            # 高斯模糊制造水墨晕染
            overlay = overlay.filter(ImageFilter.GaussianBlur(radius=8))

            self.img = Image.alpha_composite(
                self.img.convert("RGBA"), overlay
            ).convert("RGB")
            self.draw = ImageDraw.Draw(self.img)

    # ── 中景山 ──
    def _draw_mid_mountains(self, els: dict):
        if not els["has_mountains"]:
            return

        n_peaks = self.rng.randint(2, 4)
        base_y = int(self.h * 0.70)

        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        points = [(0, base_y)]
        for i in range(n_peaks):
            cx = int(self.w * (i + 0.5) / n_peaks)
            peak_h = self.rng.randint(int(self.h * 0.08), int(self.h * 0.18))
            lx = int(self.w * i / n_peaks)
            rx = int(self.w * (i + 1) / n_peaks)

            for _ in range(2):
                mx = lx + (cx - lx) * self.rng.uniform(0.2, 0.8)
                my = base_y - peak_h * self.rng.uniform(0.5, 0.9)
                points.append((int(mx), int(my)))
            points.append((cx, int(base_y - peak_h)))

            for _ in range(1):
                mx = cx + (rx - cx) * self.rng.uniform(0.2, 0.8)
                my = base_y - peak_h * self.rng.uniform(0.3, 0.7)
                points.append((int(mx), int(my)))

        points.append((self.w, base_y))
        d.polygon(points, fill=(*self.INK_MID, 200))

        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=3))
        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    # ── 日月 ──
    def _draw_sun_or_moon(self, els: dict):
        if els["has_moon"]:
            self._draw_celestial_body(is_moon=True)
        elif els["has_sun"]:
            self._draw_celestial_body(is_moon=False)

    def _draw_celestial_body(self, is_moon: bool):
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        x = self.rng.randint(int(self.w * 0.55), int(self.w * 0.85))
        y = self.rng.randint(int(self.h * 0.12), int(self.h * 0.30))
        r = self.rng.randint(45, 80)

        if is_moon:
            color = (240, 235, 220)
            alpha = 220
        else:
            color = (250, 200, 130)
            alpha = 120

        # 光晕
        for i in range(3):
            rr = r + 15 + i * 15
            d.ellipse([x - rr, y - rr, x + rr, y + rr],
                      fill=(*color, alpha // (i + 2)))

        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=4))
        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

        # 本体
        d2 = ImageDraw.Draw(self.img)
        d2.ellipse([x - r, y - r, x + r, y + r], fill=color)

    # ── 水面 ──
    def _draw_water(self, els: dict):
        if not els["has_water"]:
            return

        water_y = int(self.h * 0.72)
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        # 水面底色
        d.rectangle([(0, water_y), (self.w, self.h)], fill=(*self.INK_FAINT, 60))

        # 水纹
        for i in range(self.rng.randint(6, 15)):
            y = water_y + 15 + i * ((self.h - water_y) // 15)
            x0 = self.rng.randint(0, self.w // 4)
            x1 = self.rng.randint(3 * self.w // 4, self.w)
            d.arc([x0, y - 10, x1, y + 10], 0, 180,
                  fill=(*self.INK_LIGHT, 50), width=1)

        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=2))
        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    # ── 雾气层 ──
    def _draw_mist_layer(self, intensity: float):
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        mist_y_start = int(self.h * 0.35)
        mist_y_end = int(self.h * 0.65)
        band_h = mist_y_end - mist_y_start

        for y in range(mist_y_start, mist_y_end):
            t = (y - mist_y_start) / band_h
            # 中间最浓，两侧淡
            alpha = int(100 * intensity * math.sin(t * math.pi))
            alpha = min(180, alpha)
            d.line([(0, y), (self.w, y)], fill=(255, 252, 245, alpha))

        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=20))
        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    # ── 近景：树、舟、人、桥 ──
    def _draw_near_elements(self, els: dict):
        if els["has_trees"]:
            self._draw_trees(els)
        if els["has_boat"]:
            self._draw_boat()
        if els["has_figure"] and not els["has_boat"]:
            pass  # 人物太复杂，暂略
        if els["has_bridge"]:
            self._draw_bridge()
        if els["has_birds"]:
            self._draw_birds()

    def _draw_trees(self, els: dict):
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        # 近景树，画在画面一侧
        side = "left" if self.rng.random() < 0.5 else "right"
        n_trees = self.rng.randint(1, 3)

        for i in range(n_trees):
            if side == "left":
                bx = 20 + i * 50
            else:
                bx = self.w - 20 - i * 50

            by = int(self.h * 0.55)
            trunk_h = self.rng.randint(int(self.h * 0.25), int(self.h * 0.40))

            # 树干
            for t in range(3):
                dx = self.rng.randint(-2, 2)
                d.line([(bx + dx, by), (bx + dx, by - trunk_h)],
                       fill=(*self.INK_DARK, 180 - t * 50), width=3 - t)

            # 树冠（松树/柳树/杂树）
            if els.get("has_willow"):
                self._draw_willow_crown(d, bx, by - trunk_h, trunk_h)
            else:
                self._draw_pine_crown(d, bx, by - trunk_h, trunk_h, els)

        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=1))
        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    def _draw_pine_crown(self, d, cx, cy, h, els):
        """松树/杂树冠"""
        for layer in range(3):
            y = cy + layer * h // 5
            r = int((h // 3) * (1 - layer * 0.2))
            for _ in range(5):
                ox = self.rng.randint(-r // 2, r // 2)
                oy = self.rng.randint(-r // 4, r // 4)
                d.ellipse([cx - r + ox, y - r // 2 + oy,
                           cx + r + ox, y + r // 2 + oy],
                          fill=(*self.INK_MID, 180 - layer * 40))

    def _draw_willow_crown(self, d, cx, cy, h):
        """柳树冠"""
        for _ in range(12):
            ex = cx + self.rng.randint(-h // 2, h // 2)
            ey = cy + self.rng.randint(-h // 6, h // 3)
            # 下垂枝条
            d.line([(ex, ey), (ex + self.rng.randint(-10, 10), ey + h // 2)],
                   fill=(*self.INK_LIGHT, 100), width=1)

    def _draw_boat(self):
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        bx = self.rng.randint(int(self.w * 0.3), int(self.w * 0.6))
        by = int(self.h * 0.74)
        bw = self.rng.randint(50, 90)

        # 船身
        d.arc([bx - bw // 2, by - 15, bx + bw // 2, by + 15],
              180, 0, fill=(*self.INK_DARK, 200), width=3)

        # 篷
        if self.rng.random() < 0.6:
            d.arc([bx - bw // 4, by - 45, bx + bw // 4, by - 5],
                  180, 0, fill=(*self.INK_MID, 160), width=2)

        # 人
        d.ellipse([bx - 8, by - 30, bx + 8, by - 14],
                  fill=(*self.INK_DARK, 200))

        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    def _draw_bridge(self):
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        bx = int(self.w * 0.45)
        by = int(self.h * 0.68)
        bw = self.rng.randint(140, 220)

        # 拱桥
        d.arc([bx - bw // 2, by - 40, bx + bw // 2, by + 40],
              180, 0, fill=(*self.INK_MID, 180), width=3)

        # 桥面
        d.line([(bx - bw // 2, by - 5), (bx + bw // 2, by - 5)],
               fill=(*self.INK_DARK, 120), width=2)

        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    def _draw_birds(self):
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        for _ in range(self.rng.randint(2, 6)):
            bx = self.rng.randint(int(self.w * 0.3), int(self.w * 0.7))
            by = self.rng.randint(int(self.h * 0.10), int(self.h * 0.30))
            # 飞鸟简笔画（V 形）
            size = self.rng.randint(4, 8)
            d.arc([bx - size, by - size, bx, by],
                  225, 315, fill=(*self.INK_DARK, 180), width=1)
            d.arc([bx, by - size, bx + size, by],
                  225, 315, fill=(*self.INK_DARK, 180), width=1)

        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    # ── 纸张纹理 ──
    def _apply_paper_texture(self, img: Image.Image) -> Image.Image:
        """添加宣纸纹理"""
        texture = Image.new("L", (self.w, self.h))
        td = ImageDraw.Draw(texture)

        # 纤维噪点
        for _ in range(self.w * self.h // 40):
            x = self.rng.randint(0, self.w - 1)
            y = self.rng.randint(0, self.h - 1)
            val = self.rng.randint(245, 255)
            texture.putpixel((x, y), val)

        texture = texture.filter(ImageFilter.GaussianBlur(radius=0.5))

        # 叠加
        img_rgba = img.convert("RGBA")
        textured = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        textured.paste(img_rgba, (0, 0))

        # 用纹理做蒙版
        for x in range(0, self.w, 4):
            for y in range(0, self.h, 4):
                t = texture.getpixel((min(x, self.w - 1), min(y, self.h - 1)))
                if t < 252:
                    px = list(img_rgba.getpixel((x, y)))
                    px = [min(255, max(0, c - (252 - t) // 3)) for c in px[:3]] + [px[3]]
                    textured.putpixel((x, y), tuple(px))

        return textured.convert("RGB")

    # ── 暗角 ──
    def _add_vignette(self, img: Image.Image) -> Image.Image:
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        cx, cy = self.w / 2, self.h / 2
        max_r = math.sqrt(cx ** 2 + cy ** 2)

        for y in range(0, self.h, 3):
            for x in range(0, self.w, 3):
                dist = math.sqrt((x - cx) ** 2 + (y - cy) ** 2) / max_r
                if dist > 0.7:
                    alpha = int(min(80, (dist - 0.7) * 250))
                    d.rectangle([x, y, x + 3, y + 3],
                                fill=(30, 25, 20, alpha))

        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=8))
        return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    # ── 题诗 ──
    def _draw_calligraphy(self, text: str):
        if len(text) > 40:
            text = text[:40] + "…"
        font = self._load_cjk_font(24)

        # 竖排书写（右上方）
        chars_per_col = 5
        x_start = self.w - 100
        y_start = int(self.h * 0.55)

        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        for i, ch in enumerate(text):
            col = i // chars_per_col
            row = i % chars_per_col
            if col >= 2:  # 最多两列
                break
            x = x_start + col * 35
            y = y_start + row * 32
            d.text((x, y), ch, fill=(*self.INK_LIGHT, 180), font=font)

        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    # ── 印章 ──
    def _draw_seal(self):
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        sx, sy, ss = self.w - 80, self.h - 80, 50
        d.rectangle([sx - ss // 2, sy - ss // 2, sx + ss // 2, sy + ss // 2],
                    outline=(*self.SEAL_RED, 160), width=2)
        font = self._load_cjk_font(22)

        d.text((sx - 18, sy - 14), "诗", fill=(*self.SEAL_RED, 180), font=font)
        d.text((sx - 18, sy + 2), "境", fill=(*self.SEAL_RED, 180), font=font)

        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)
