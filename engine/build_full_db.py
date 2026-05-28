"""
诗境 — 从 chinese-poetry 全量数据构建 SQLite 数据库
"""
import sqlite3
import json
from pathlib import Path
from opencc import OpenCC

cc = OpenCC('t2s')  # 繁体→简体

RAW_DIR = Path(__file__).parent.parent / "poetry_raw"
DB_PATH = Path(__file__).parent / "poetry.db"

DYNASTY_MAP = {
    "全唐诗": "唐", "宋词": "宋", "五代诗词": "五代",
    "楚辞": "先秦", "诗经": "先秦", "元曲": "元",
    "曹操诗集": "东汉", "纳兰性德": "清",
    "蒙学": "宋", "论语": "先秦", "四书五经": "先秦",
    "幽梦影": "清",
}

# 目录名 → 默认作者（当 JSON 中无 author 字段时使用）
DEFAULT_AUTHOR = {
    "曹操诗集": "曹操",
    "纳兰性德": "纳兰性德",
    "楚辞": "屈原",
    "诗经": "佚名",
    "论语": "孔子",
    "蒙学": "佚名",
    "四书五经": "佚名",
    "幽梦影": "张潮",
}

def build():
    # 删除旧库
    if DB_PATH.exists():
        DB_PATH.unlink()

    db = sqlite3.connect(str(DB_PATH))
    db.execute("PRAGMA journal_mode=OFF")
    db.execute("PRAGMA synchronous=0")

    db.execute("""
        CREATE TABLE poems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            poet TEXT NOT NULL,
            dynasty TEXT DEFAULT '',
            content TEXT NOT NULL,
            tags TEXT DEFAULT ''
        )
    """)
    db.execute("""
        CREATE VIRTUAL TABLE poems_fts
        USING fts5(title, poet, dynasty, content, tags, content=poems, content_rowid=id)
    """)
    db.executescript("""
        CREATE TRIGGER poems_ai AFTER INSERT ON poems BEGIN
            INSERT INTO poems_fts(rowid, title, poet, dynasty, content, tags)
            VALUES (new.id, new.title, new.poet, new.dynasty, new.content, new.tags);
        END;
    """)

    total = 0
    seen = set()

    # 每种目录匹配不同的 JSON 文件模式
    DIR_PATTERNS = {
        "全唐诗": ["poet.tang.*.json", "poet.song.*.json", "唐诗三百首.json"],
        "宋词": ["ci.song.*.json", "宋词三百首.json"],
        "五代诗词": ["poet.*.json", "*.json"],
        "楚辞": ["*.json"],
        "诗经": ["*.json"],
        "元曲": ["*.json"],
        "曹操诗集": ["*.json"],
        "纳兰性德": ["*.json"],
    }

    for subdir_name, dynasty in DYNASTY_MAP.items():
        subdir = RAW_DIR / subdir_name
        if not subdir.exists():
            continue

        patterns = DIR_PATTERNS.get(subdir_name, ["*.json"])
        json_files = []
        for pat in patterns:
            json_files.extend(sorted(subdir.glob(pat)))
        json_files = sorted(set(json_files))
        print(f"\n[{subdir_name}] {len(json_files)} files")

        for jf in json_files:
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
            except Exception:
                continue

            # 按文件名检测真实朝代
            name = jf.name.lower()
            if "tang" in name or "唐诗" in name: file_dynasty = "唐"
            elif "song" in name or "宋词" in name or "ci.song" in name: file_dynasty = "宋"
            elif "yuan" in name or "元曲" in name: file_dynasty = "元"
            else: file_dynasty = dynasty

            default_author = DEFAULT_AUTHOR.get(subdir_name, "")

            batch = []
            for item in data:
                author = cc.convert((item.get("author") or default_author or "").strip())
                title = cc.convert((item.get("title") or item.get("rhythmic") or "").strip())
                paras = item.get("paragraphs", item.get("content", item.get("lines", [])))
                if isinstance(paras, str):
                    if paras.startswith("[") and paras.endswith("]"):
                        try:
                            import ast
                            paras = ast.literal_eval(paras)
                        except Exception:
                            paras = [paras]
                    else:
                        paras = [paras]
                content = "\n".join(cc.convert(str(p)) for p in paras if p and isinstance(p, (str, int, float)))

                if not author or not title or len(content) < 4:
                    continue

                key = f"{author}|{title}|{content[:20]}"  # 对齐 rebuild_db.py
                if key in seen:
                    continue
                seen.add(key)

                tags = _guess_tags(content + title)
                batch.append((title, author, file_dynasty, content, ",".join(tags)))

            if batch:
                db.executemany(
                    "INSERT INTO poems (title, poet, dynasty, content, tags) VALUES (?,?,?,?,?)",
                    batch
                )
                total += len(batch)

            if total % 5000 == 0:
                db.commit()
                print(f"  {total} poems...", end="\r")

    db.commit()

    # 精选标签增强（李白杜甫苏轼等）
    FAMOUS_TAGS = {
        ("静夜思", "李白"): "思乡,月夜",
        ("将进酒", "李白"): "豪放,饮酒,人生",
        ("行路难", "李白"): "人生,励志",
        ("望庐山瀑布", "李白"): "山水,壮丽",
        ("蜀道难", "李白"): "山水,豪放",
        ("春望", "杜甫"): "忧国,战乱",
        ("登高", "杜甫"): "悲秋,人生",
        ("水调歌头", "苏轼"): "中秋,思念,豁达",
        ("念奴娇·赤壁怀古", "苏轼"): "怀古,豪放",
        ("声声慢", "李清照"): "忧愁,婉约",
        ("虞美人", "李煜"): "亡国,哀愁",
    }
    for (title, poet), tags in FAMOUS_TAGS.items():
        db.execute(
            "UPDATE poems SET tags=? WHERE title LIKE ? AND poet LIKE ?",
            (tags, f"%{title}%", f"%{poet}%")
        )

    db.commit()
    count = db.execute("SELECT COUNT(*) FROM poems").fetchone()[0]
    print(f"\nDone: {count} poems imported")
    db.close()


def _guess_tags(text: str) -> list[str]:
    tags = set()
    kw_map = {
        "思乡": ["思乡", "故乡", "故园", "归", "家", "思归"],
        "离别": ["送", "别", "离", "辞", "赠别", "留别"],
        "边塞": ["塞", "征", "战", "沙场", "胡", "羌", "关山"],
        "山水": ["山", "水", "江", "河", "湖", "海", "溪", "泉", "石", "峰"],
        "田园": ["田", "村", "农", "桑", "耕", "圃"],
        "爱情": ["相思", "情", "念", "君", "妾", "鸳鸯", "红颜"],
        "怀古": ["古", "昔", "旧", "故", "遗", "怀古"],
        "咏物": ["花", "鸟", "月", "雪", "梅", "竹", "柳", "松", "咏"],
        "饮酒": ["酒", "醉", "饮", "杯", "樽", "酌"],
        "羁旅": ["客", "旅", "舟", "泊", "驿", "行旅"],
        "闺怨": ["闺", "怨", "泪", "愁绪", "春怨"],
        "励志": ["志", "勉", "励", "奋"],
        "隐逸": ["隐", "逸", "闲", "幽", "独"],
        "节日": ["元日", "端午", "中秋", "重阳", "七夕", "清明", "除夕"],
        "悼亡": ["悼", "亡", "墓", "祭"],
        "叙事": ["行", "歌", "篇", "吟"],
    }
    for tag, keywords in kw_map.items():
        if any(kw in text for kw in keywords):
            tags.add(tag)
    return list(tags) if tags else ["其他"]


if __name__ == "__main__":
    build()
