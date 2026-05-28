"""
诗境 — 离线诗词检索引擎
基于 SQLite FTS5 + jieba 分词 + snippet 高亮
"""
import sqlite3
import json as _json
import re
import requests
import jieba
from pathlib import Path

DB_PATH = Path(__file__).parent / "poetry.db"


class SearchEngine:
    def __init__(self, ollama_url: str = "http://127.0.0.1:11434"):
        self.ollama_url = ollama_url
        self._available = None
        self._model = None
        self._ensure_db()

    def _ensure_db(self):
        if not DB_PATH.exists():
            from engine.build_poetry_db import build
            build()

    def _check_available(self) -> bool:
        if self._available is not None and self._available:
            return True
        try:
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=3)
            if resp.status_code == 200:
                models = [m["name"] for m in resp.json().get("models", [])]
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

    def status(self) -> dict:
        try:
            db = sqlite3.connect(str(DB_PATH))
            count = db.execute("SELECT COUNT(*) FROM poems").fetchone()[0]
            db.close()
            ollama_ok = self._check_available()
            return {"available": True, "poem_count": count, "source": "sqlite",
                    "llm_available": ollama_ok, "llm_model": self._model}
        except Exception:
            return {"available": False, "poem_count": 0, "source": "none"}

    def search(self, query: str, offset: int = 0, limit: int = 20) -> dict:
        """全文搜索，jieba 分词 + snippet 高亮 + 分页"""
        if not query.strip():
            return {"query": query, "results": [], "error": "请输入搜索词"}

        db = sqlite3.connect(str(DB_PATH))
        db.row_factory = sqlite3.Row
        fts_query = self._build_fts_query(query)

        rows = db.execute(
            """SELECT p.id, p.title, p.poet, p.dynasty, p.content, p.tags,
                      snippet(poems_fts, 3, '<mark>', '</mark>', '……', 40) AS highlight,
                      rank
               FROM poems_fts f
               JOIN poems p ON p.id = f.rowid
               WHERE poems_fts MATCH ?
                 AND length(p.content) > 20
                 AND p.title NOT LIKE '句%'
                 AND p.title NOT LIKE '诗%句%'
               ORDER BY
                 CASE WHEN p.title = ? THEN 0 ELSE 1 END,
                 rank
               LIMIT ? OFFSET ?""",
            (fts_query, query, limit, offset)
        ).fetchall()

        results = []
        for r in rows:
            relevance = self._classify_relevance(query, r["title"], r["poet"], r["tags"])
            preview = r["highlight"] or r["content"].replace("\n", " ")[:60]
            results.append({
                "rank": offset + len(results) + 1,
                "relevance": relevance,
                "poem_title": r["title"],
                "poet": r["poet"],
                "dynasty": r["dynasty"],
                "preview": preview,
                "themes": r["tags"].split(",") if r["tags"] else [],
                "why": self._why_text(relevance, r["poet"], r["title"]),
                "_id": r["id"],
            })

        if not results:
            results = self._fallback_like_search(db, query)

        total = db.execute(
            """SELECT COUNT(*) FROM poems_fts f
               JOIN poems p ON p.id = f.rowid
               WHERE poems_fts MATCH ?
                 AND length(p.content) > 20
                 AND p.title NOT LIKE '句%'""",
            (fts_query,)
        ).fetchone()[0] if results else len(results)

        db.close()
        return {
            "query": query, "source": "sqlite", "results": results,
            "total": total, "has_more": offset + limit < total,
            "offset": offset + limit,
        }

    def get_detail(self, title: str = "", poet: str = "",
                   poem_id: int = 0) -> dict:
        """获取单首诗词完整详情（优先用 ID 精确查询）"""
        db = sqlite3.connect(str(DB_PATH))
        db.row_factory = sqlite3.Row

        row = None

        # 1. 主键直查（零歧义）
        if poem_id:
            row = db.execute(
                "SELECT * FROM poems WHERE id=?", (poem_id,)
            ).fetchone()

        # 2. 标题+诗人匹配
        if not row and poet and title:
            row = db.execute(
                "SELECT * FROM poems WHERE title LIKE ? AND poet=? LIMIT 1",
                (f"%{title}%", poet)
            ).fetchone()

        # 3. 仅标题模糊匹配
        if not row and title:
            row = db.execute(
                "SELECT * FROM poems WHERE title LIKE ? LIMIT 1",
                (f"%{title}%",)
            ).fetchone()

        db.close()

        if row:
            result = {
                "source": "sqlite",
                "poem_title": row["title"],
                "poet": row["poet"],
                "dynasty": row["dynasty"],
                "poem_text": row["content"],
                "translation": "",
                "appreciation": "",
                "poet_bio": f"{row['poet']}，{row['dynasty']}代诗人。",
                "themes": row["tags"].split(",") if row["tags"] else [],
            }
            # 尝试用 LLM 补充译文和赏析
            if self._check_available():
                try:
                    enriched = self._enrich_with_llm(
                        row["title"], row["poet"], row["dynasty"], row["content"]
                    )
                    if enriched.get("translation"):
                        result["translation"] = enriched["translation"]
                    if enriched.get("appreciation"):
                        result["appreciation"] = enriched["appreciation"]
                    if enriched.get("poet_bio") and len(enriched.get("poet_bio", "")) > 10:
                        result["poet_bio"] = enriched["poet_bio"]
                except Exception:
                    pass  # LLM 不可用时静默跳过
            return result

        return {"source": "sqlite", "error": f"未找到《{title}》"}

    def get_poems_by_poet(self, poet: str) -> list:
        """获取某诗人的所有作品"""
        db = sqlite3.connect(str(DB_PATH))
        db.row_factory = sqlite3.Row
        rows = db.execute(
            "SELECT id, title, poet, dynasty, content, tags FROM poems "
            "WHERE poet=? AND length(content)>20 "
            "ORDER BY id LIMIT 100",
            (poet,)
        ).fetchall()
        db.close()
        return [{"_id": r["id"], "poem_title": r["title"], "poet": r["poet"],
                 "dynasty": r["dynasty"],
                 "preview": r["content"].replace("\n"," ")[:60],
                 "themes": r["tags"].split(",") if r["tags"] else []}
                for r in rows]

    def get_poems_by_tag(self, tag: str, limit: int = 20) -> list:
        """按标签查询"""
        db = sqlite3.connect(str(DB_PATH))
        db.row_factory = sqlite3.Row
        rows = db.execute(
            "SELECT id, title, poet, dynasty, content, tags FROM poems "
            "WHERE tags LIKE ? AND length(content)>20 "
            "AND title NOT LIKE '句%' "
            "ORDER BY id DESC LIMIT ?",
            (f"%{tag}%", limit)
        ).fetchall()
        db.close()
        return [{"_id": r["id"], "poem_title": r["title"], "poet": r["poet"],
                 "dynasty": r["dynasty"],
                 "preview": r["content"].replace("\n"," ")[:60],
                 "themes": r["tags"].split(",") if r["tags"] else []}
                for r in rows]

    def random_poems(self, count: int = 5, tag: str = "") -> list:
        """随机推荐"""
        db = sqlite3.connect(str(DB_PATH))
        db.row_factory = sqlite3.Row
        if tag:
            rows = db.execute(
                "SELECT id, title, poet, dynasty, content, tags FROM poems "
                "WHERE tags LIKE ? AND length(content)>20 "
                "AND title NOT LIKE '句%' "
                "ORDER BY RANDOM() LIMIT ?",
                (f"%{tag}%", count)
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT id, title, poet, dynasty, content, tags FROM poems "
                "WHERE length(content)>20 AND title NOT LIKE '句%' "
                "ORDER BY RANDOM() LIMIT ?",
                (count,)
            ).fetchall()
        db.close()
        return [{"_id": r["id"], "poem_title": r["title"], "poet": r["poet"],
                 "dynasty": r["dynasty"],
                 "preview": r["content"].replace("\n"," ")[:80],
                 "themes": r["tags"].split(",") if r["tags"] else []}
                for r in rows]

    def get_all_themes(self) -> list:
        """获取所有标签及计数"""
        db = sqlite3.connect(str(DB_PATH))
        rows = db.execute(
            "SELECT tags FROM poems WHERE tags!='' AND tags!='其他'"
        ).fetchall()
        db.close()
        from collections import Counter
        counter = Counter()
        for (tags,) in rows:
            for t in tags.split(","):
                t = t.strip()
                if t and t != "其他":
                    counter[t] += 1
        return [{"name": t, "count": c} for t, c in counter.most_common(30)]

    def _enrich_with_llm(self, title: str, poet: str, dynasty: str,
                         content: str) -> dict:
        """调用 LLM 生成译文和赏析"""
        excerpt = content[:200].replace("\n", " ")
        prompt = (
            f"请为这首诗词提供白话译文和赏析。只输出 JSON，不要其他文字。\n\n"
            f"诗词：《{title}》作者：{poet}（{dynasty}）\n{excerpt}\n\n"
            f'{{"translation":"白话译文","appreciation":"名句赏析",'
            f'"poet_bio":"{poet}的生平简介"}}'
        )
        payload = {
            "model": self._model or "qwen2.5:3b",
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.5, "num_predict": 400},
        }
        resp = requests.post(
            f"{self.ollama_url}/api/generate", json=payload, timeout=30
        )
        resp.raise_for_status()
        raw = resp.json().get("response", "")
        m = re.search(r"\{[\s\S]*\}", raw)
        if m:
            try:
                return _json.loads(m.group(0))
            except Exception:
                pass
        return {}

    # ── helpers ──

    def _build_fts_query(self, query: str) -> str:
        """FTS5 查询 — jieba 分词 + 短语匹配"""
        words = [w for w in jieba.cut(query) if len(w.strip()) >= 1]
        if not words:
            return f'"{query}"'
        phrase = f'"{query}"'
        # 单/双词：OR 匹配（宽松）
        if len(words) <= 2:
            return f'({phrase}) OR ({" OR ".join(f"{w} OR {w}*" for w in words)})'
        # 多词：短语 + 各词必须都有（精确）
        word_ands = " AND ".join(f'("{w}" OR {w}*)' for w in words[:5])
        return f'({phrase}) OR ({word_ands})'

    def _classify_relevance(self, query: str, title: str, poet: str,
                            tags: str) -> str:
        q = query.strip().lower()
        if q in title.lower():
            return "直接匹配"
        if q in poet.lower():
            return "高度相关"
        if q in tags.lower():
            return "主题相关"
        return "意象相关"

    def _why_text(self, relevance: str, poet: str, title: str) -> str:
        if relevance == "直接匹配":
            return "标题精确命中"
        elif relevance == "高度相关":
            return f"{poet}代表作"
        elif relevance == "主题相关":
            return f"主题匹配「{title}」"
        return "内容相关"

    def _fallback_like_search(self, db, query: str) -> list:
        """FTS 无结果时的 LIKE 回退"""
        q = f"%{query}%"
        rows = db.execute(
            """SELECT * FROM poems
               WHERE title LIKE ? OR poet LIKE ? OR content LIKE ? OR tags LIKE ?
               ORDER BY id ASC LIMIT 10""",
            (q, q, q, q)
        ).fetchall()

        results = []
        for r in rows:
            preview = r["content"].replace("\n", " ")[:60]
            if len(r["content"]) > 60:
                preview += "……"
            results.append({
                "rank": len(results) + 1,
                "relevance": "主题相关",
                "poem_title": r["title"],
                "poet": r["poet"],
                "dynasty": r["dynasty"],
                "preview": preview,
                "themes": r["tags"].split(",") if r["tags"] else [],
                "why": f"{r['poet']}作品",
                "_id": r["id"],
            })
        return results
