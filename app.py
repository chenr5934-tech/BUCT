"""
诗境 — 古诗词交互游戏
Flask 后端主程序
"""
import sys
import json
import uuid
import re
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory

# ---- 配置 ----
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# ── 简易速率限制 ──
import time as _time
from collections import defaultdict
_rate_limits = defaultdict(list)

def check_rate_limit(key, max_req=30, window=60):
    """每个 key 每 window 秒最多 max_req 次请求"""
    now = _time.time()
    _rate_limits[key] = [t for t in _rate_limits[key] if now - t < window]
    if len(_rate_limits[key]) >= max_req:
        return False
    _rate_limits[key].append(now)
    return True

# 清理旧的输出文件（保留最近 20 个）
def cleanup_output(keep=20):
    files = sorted(OUTPUT_DIR.glob("*"), key=lambda f: f.stat().st_mtime, reverse=True)
    for f in files[keep:]:
        try: f.unlink()
        except Exception: pass

cleanup_output()

app = Flask(__name__, static_folder="static", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50MB max upload

# 禁用静态文件缓存
@app.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# ---- 引擎导入 ----
sys.path.insert(0, str(BASE_DIR))
from engine.poem import PoemEngine
from engine.image_gen import ImageGenEngine
from engine.tts import TTSEngine
from engine.search import SearchEngine
from engine.community import init_community, register, login, get_profile, update_profile, create_post, get_posts, toggle_like

poem_engine = PoemEngine()
image_engine = ImageGenEngine(output_dir=OUTPUT_DIR)
tts_engine = TTSEngine(output_dir=OUTPUT_DIR)
search_engine = SearchEngine()
init_community()  # 创建社区表


# ============================================================
#  路由
# ============================================================

@app.route("/")
def index():
    """前端入口 — 重定向到 app.html 绕过浏览器缓存"""
    from flask import redirect
    return redirect("/app.html", code=302)


@app.route("/api/generate", methods=["POST"])
def api_generate():
    if not check_rate_limit("generate", max_req=10):
        return jsonify({"error": "请求过于频繁，请稍后再试"}), 429
    data = request.get_json(silent=True) or {}
    mood = data.get("mood", "").strip()
    fusion = data.get("fusion", [])  # 融合意象列表
    style = data.get("style", "auto")  # 诗体：auto/wuyan/qiyan/ci
    force_fallback = data.get("fallback", False)  # 手动离线模式

    if not mood and not fusion:
        return jsonify({"error": "请输入您的心境"}), 400

    session_id = str(uuid.uuid4())[:8]

    try:
        # 1. 诗词生成
        poem_result = poem_engine.generate(
            mood=mood, fusion=fusion, style=style,
            force_fallback=force_fallback,
        )

        # 2. 图像生成
        image_result = image_engine.generate(
            visual_desc=poem_result["visual_description"],
            session_id=session_id,
            force_fallback=force_fallback,
        )

        # 3. 语音合成
        audio_result = tts_engine.synthesize(
            text=poem_result["poem_text"],
            session_id=session_id,
        )

        return jsonify({
            "session_id": session_id,
            "poem": {
                "title": poem_result["title"],
                "author_style": poem_result["author_style"],
                "text": poem_result["poem_text"],
                "lines": poem_result["lines"],
            },
            "image": {
                "url": f"/output/{image_result['filename']}",
                "width": image_result.get("width", 1024),
                "height": image_result.get("height", 1024),
            },
            "audio": {
                "url": f"/output/{audio_result['filename']}",
            },
            "elements": poem_result.get("elements", []),
            "annotation": poem_result.get("annotation", ""),
            "fallback": poem_result.get("fallback", False),
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"生成失败：{str(e)}"}), 500


@app.route("/api/search", methods=["POST"])
def api_search():
    if not check_rate_limit("search", max_req=60):
        return jsonify({"error": "请求过于频繁，请稍后再试"}), 429
    data = request.get_json(silent=True) or {}
    query = data.get("query", "").strip()
    offset = data.get("offset", 0)
    limit = data.get("limit", 20)
    if not query:
        return jsonify({"found": False, "error": "请输入搜索词"}), 400

    try:
        result = search_engine.search(query, offset=offset, limit=limit)
        return jsonify(result)
    except Exception as e:
        return jsonify({"found": False, "error": str(e)}), 500


@app.route("/api/poem-detail", methods=["POST"])
def api_poem_detail():
    """
    诗词详情接口 — 点击搜索结果后获取完整信息
    POST JSON: { "title": "静夜思", "poet": "李白" }
    """
    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    poet = data.get("poet", "").strip()
    poem_id = data.get("id", 0)

    if not title and not poem_id:
        return jsonify({"error": "请提供诗词标题或ID"}), 400

    try:
        result = search_engine.get_detail(title=title, poet=poet, poem_id=poem_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/poems-by-poet", methods=["POST"])
def api_poems_by_poet():
    """按诗人查询所有作品"""
    data = request.get_json(silent=True) or {}
    poet = data.get("poet", "").strip()
    if not poet:
        return jsonify({"error": "请提供诗人名称"}), 400
    try:
        results = search_engine.get_poems_by_poet(poet)
        return jsonify({"poet": poet, "count": len(results), "results": results})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/poems-by-tag", methods=["POST"])
def api_poems_by_tag():
    """按标签/主题查询诗词"""
    data = request.get_json(silent=True) or {}
    tag = data.get("tag", "").strip()
    limit = data.get("limit", 20)
    if not tag:
        return jsonify({"error": "请提供标签名称"}), 400
    try:
        results = search_engine.get_poems_by_tag(tag, limit)
        return jsonify({"tag": tag, "count": len(results), "results": results})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/random", methods=["POST"])
def api_random():
    """随机推荐诗词"""
    data = request.get_json(silent=True) or {}
    count = data.get("count", 5)
    tag = data.get("tag", "")  # 可选，按标签随机
    try:
        results = search_engine.random_poems(count, tag)
        return jsonify({"results": results})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/themes", methods=["GET"])
def api_themes():
    """获取所有主题标签"""
    try:
        themes = search_engine.get_all_themes()
        return jsonify({"themes": themes})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/tts", methods=["POST"])
def api_tts():
    """独立的 TTS 接口"""
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    if not text:
        return jsonify({"error": "请输入文本"}), 400

    result = tts_engine.synthesize(text=text, session_id=str(uuid.uuid4())[:8])
    return jsonify({"url": f"/output/{result['filename']}"})


@app.route("/output/<path:filename>")
def serve_output(filename):
    """提供 output 目录下的静态文件"""
    # 仅允许图片和音频文件
    if not re.search(r'\.(jpg|jpeg|png|mp3|wav)$', filename, re.I):
        return jsonify({"error": "不允许的文件类型"}), 403
    return send_from_directory(str(OUTPUT_DIR), filename)


# ── 社区接口 ──

@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    result = register(data.get("username", ""), data.get("password", ""),
                      data.get("phone", ""), data.get("display_name", ""))
    return jsonify(result)


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    result = login(data.get("username", ""), data.get("password", ""))
    return jsonify(result)


@app.route("/api/profile", methods=["POST"])
def api_profile():
    data = request.get_json(silent=True) or {}
    action = data.get("action", "get")
    if action == "update":
        result = update_profile(data.get("token", ""),
                                data.get("display_name", ""),
                                data.get("avatar", ""),
                                data.get("bio", ""))
    else:
        result = get_profile(data.get("token", ""))
    return jsonify(result)


@app.route("/api/posts", methods=["POST"])
def api_posts():
    data = request.get_json(silent=True) or {}
    # action=get 获取帖子列表, action=create 发帖, action=like 点赞
    action = data.get("action", "get")
    token = data.get("token", "")
    if action == "create":
        result = create_post(token, data.get("content", ""),
                            data.get("images", []), data.get("poem_ref", ""))
    elif action == "like":
        result = toggle_like(token, data.get("post_id", 0))
    else:
        result = get_posts(token, data.get("offset", 0), data.get("limit", 20))
    return jsonify(result)


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """上传图片到社区帖子"""
    if "file" not in request.files:
        return jsonify({"error": "请选择图片"}), 400
    f = request.files["file"]
    if not f.filename:
        return jsonify({"error": "空文件"}), 400
    # 限制文件类型和大小
    ext = Path(f.filename).suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        return jsonify({"error": "仅支持 JPG/PNG/WebP"}), 400
    data = f.read()
    if len(data) > 5 * 1024 * 1024:
        return jsonify({"error": "图片不超过 5MB"}), 400
    filename = f"upload_{uuid.uuid4().hex[:8]}{ext}"
    filepath = OUTPUT_DIR / filename
    filepath.write_bytes(data)
    return jsonify({"ok": True, "url": f"/output/{filename}"})


@app.route("/api/health")
def api_health():
    """健康检查"""
    return jsonify({
        "status": "ok",
        "poem_engine": poem_engine.status(),
        "image_engine": image_engine.status(),
        "tts_engine": tts_engine.status(),
        "search_engine": search_engine.status(),
    })


# ============================================================
#  启动
# ============================================================

if __name__ == "__main__":
    import os
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    if debug_mode:
        print("\n╔══════════════════════════════╗")
        print("║     诗境 · 古诗词交互游戏   ║")
        print("╚══════════════════════════════╝")
        print(f"\n  打开浏览器访问: http://127.0.0.1:5000\n")
    app.run(host="0.0.0.0", port=5000, debug=debug_mode)
