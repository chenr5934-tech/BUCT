"""全面重建诗词数据库 — 覆盖 chinese-poetry 全部目录"""
import sqlite3, json, os
from pathlib import Path
from opencc import OpenCC

cc = OpenCC('t2s')
RAW = Path(r"C:\Users\Cr\Desktop\aigc大赛\poetry_full")
DB = Path(r"C:\Users\Cr\Desktop\aigc大赛\engine\poetry.db")

# 删除旧库
if DB.exists():
    DB.unlink()

db = sqlite3.connect(str(DB))
db.execute("PRAGMA journal_mode=OFF")
db.execute("PRAGMA synchronous=0")
db.execute("""CREATE TABLE poems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL, poet TEXT NOT NULL,
    dynasty TEXT DEFAULT '', content TEXT NOT NULL, tags TEXT DEFAULT '')""")
db.execute("""CREATE VIRTUAL TABLE poems_fts
    USING fts5(title, poet, dynasty, content, tags, content=poems, content_rowid=id)""")
db.executescript("""CREATE TRIGGER poems_ai AFTER INSERT ON poems BEGIN
    INSERT INTO poems_fts(rowid, title, poet, dynasty, content, tags)
    VALUES (new.id, new.title, new.poet, new.dynasty, new.content, new.tags); END;""")

total = 0
seen = set()

TAG_MAP = {
    "思乡": ["思乡","故乡","故园","归","家","思归"],
    "离别": ["送","别","离","辞","赠别","留别"],
    "边塞": ["塞","征","战","沙场","胡","羌","关山"],
    "山水": ["山","水","江","河","湖","海","溪","泉","石","峰"],
    "田园": ["田","村","农","桑","耕","圃"],
    "爱情": ["相思","情","念","君","妾","鸳鸯","红颜"],
    "怀古": ["古","昔","旧","故","遗","怀古"],
    "咏物": ["花","鸟","月","雪","梅","竹","柳","松","咏"],
    "饮酒": ["酒","醉","饮","杯","樽","酌"],
    "羁旅": ["客","旅","舟","泊","驿","行旅"],
    "励志": ["志","勉","励","奋"],
    "隐逸": ["隐","逸","闲","幽","独"],
    "节日": ["元日","端午","中秋","重阳","七夕","清明","除夕"],
    "悼亡": ["悼","亡","墓","祭"],
    "爱国": ["国","山河","社稷","丹心","报国"],
    "叙事": ["行","歌","篇","吟"],
}

def guess_tags(text):
    tags = set()
    for tag, kws in TAG_MAP.items():
        if any(kw in text for kw in kws): tags.add(tag)
    return list(tags) if tags else ["其他"]

def import_json_files(subdir, dynasty, default_author=""):
    global total
    d = RAW / subdir
    if not d.exists(): return
    files = sorted(d.glob("*.json"))
    if not files:
        # 尝试子目录
        for sd in d.iterdir():
            if sd.is_dir():
                for jf in sorted(sd.glob("*.json")):
                    process_file(jf, dynasty, default_author)
        return
    for jf in files:
        process_file(jf, dynasty, default_author)

def detect_dynasty(jf, default_dynasty):
    """从文件名推断朝代：poet.tang.*→唐 poet.song.*→宋 ci.song.*→宋"""
    name = jf.name.lower()
    if "tang" in name or "唐诗" in name:
        return "唐"
    if "song" in name or "宋词" in name or "ci.song" in name:
        return "宋"
    if "yuan" in name or "元曲" in name:
        return "元"
    return default_dynasty

def process_file(jf, dynasty, default_author):
    global total
    dynasty = detect_dynasty(jf, dynasty)
    try:
        data = json.loads(jf.read_text(encoding="utf-8"))
    except: return
    if not isinstance(data, list): data = [data]
    batch = []
    for item in data:
        if not isinstance(item, dict): continue
        author = cc.convert((item.get("author") or item.get("poet") or default_author or "").strip())
        title = cc.convert((item.get("title") or item.get("rhythmic") or item.get("name") or "").strip())
        paras = item.get("paragraphs", item.get("content", item.get("lines", [])))
        if isinstance(paras, str):
            # ci.song 格式："['line1', 'line2']" → 解析为列表
            if paras.startswith("[") and paras.endswith("]"):
                try:
                    import ast
                    paras = ast.literal_eval(paras)
                except Exception:
                    paras = [paras]
            else:
                paras = [paras]
        if isinstance(paras, dict):
            # 蒙学等格式：递归提取所有字符串值
            def extract_strs(d):
                result = []
                for v in (d.values() if isinstance(d, dict) else d):
                    if isinstance(v, str): result.append(v)
                    elif isinstance(v, dict): result.extend(extract_strs(v))
                    elif isinstance(v, list): result.extend(extract_strs(v))
                return result
            paras = extract_strs(paras)
        content = "\n".join(cc.convert(str(p)) for p in paras if p and isinstance(p, (str, int, float)))
        if not author or not title or len(content) < 4: continue
        # ci 词牌：标题追加首句作为子标题（"念奴娇" → "念奴娇·大江东去……"）
        if item.get("rhythmic") and not item.get("title") and not item.get("name"):
            first_line = content.split("\n")[0][:15]
            if first_line and first_line not in title:
                title = f"{title}·{first_line}"
        # 去重用 作者+标题+内容前20字
        key = f"{author}|{title}|{content[:20]}"
        if key in seen: continue
        seen.add(key)
        tags = ",".join(guess_tags(content + title))
        batch.append((title, author, dynasty, content, tags))
    if batch:
        db.executemany("INSERT INTO poems (title, poet, dynasty, content, tags) VALUES (?,?,?,?,?)", batch)
        total += len(batch)
        if total % 10000 == 0:
            db.commit()
            print(f"  {total} poems...")

# === 依次导入 ===
print("导入全唐诗...")
import_json_files("全唐诗", "唐")

print("导入宋词...")
import_json_files("宋词", "宋")

print("导入御定全唐诗...")
import_json_files("御定全唐詩/json", "唐")

print("导入五代诗词...")
import_json_files("五代诗词/huajianji", "五代")
import_json_files("五代诗词/nantang", "南唐")

print("导入元曲...")
import_json_files("元曲", "元")

print("导入楚辞...")
import_json_files("楚辞", "先秦", "屈原")

print("导入诗经...")
import_json_files("诗经", "先秦", "佚名")

print("导入曹操诗集...")
import_json_files("曹操诗集", "东汉", "曹操")

print("导入纳兰性德...")
import_json_files("纳兰性德", "清", "纳兰性德")

print("导入蒙学...")
import_json_files("蒙学", "宋", "佚名")

print("导入论语...")
import_json_files("论语", "先秦", "孔子")

print("导入四书五经...")
import_json_files("四书五经", "先秦", "佚名")

print("导入幽梦影...")
import_json_files("幽梦影", "清", "张潮")

print("导入水墨唐诗...")
import_json_files("水墨唐诗", "唐")

db.commit()

# === 手工名篇补全 ===
FAMOUS = [
    ("孔雀东南飞","佚名","汉","孔雀东南飞，五里一徘徊。\n十三能织素，十四学裁衣。\n十五弹箜篌，十六诵诗书。\n十七为君妇，心中常苦悲。","叙事,爱情,乐府"),
    ("木兰诗","佚名","北朝","唧唧复唧唧，木兰当户织。\n不闻机杼声，唯闻女叹息。\n问女何所思，问女何所忆。\n女亦无所思，女亦无所忆。\n昨夜见军帖，可汗大点兵。\n军书十二卷，卷卷有爷名。\n阿爷无大儿，木兰无长兄。\n愿为市鞍马，从此替爷征。\n东市买骏马，西市买鞍鞯。\n南市买辔头，北市买长鞭。\n旦辞爷娘去，暮宿黄河边。\n不闻爷娘唤女声，但闻黄河流水鸣溅溅。\n旦辞黄河去，暮至黑山头。\n不闻爷娘唤女声，但闻燕山胡骑鸣啾啾。\n万里赴戎机，关山度若飞。\n朔气传金柝，寒光照铁衣。\n将军百战死，壮士十年归。","乐府,叙事,巾帼"),
    ("敕勒歌","佚名","北朝","敕勒川，阴山下。\n天似穹庐，笼盖四野。\n天苍苍，野茫茫，风吹草低见牛羊。","民歌,草原"),
    ("满江红","岳飞","宋","怒发冲冠，凭栏处、潇潇雨歇。\n抬望眼，仰天长啸，壮怀激烈。\n三十功名尘与土，八千里路云和月。\n莫等闲、白了少年头，空悲切。\n靖康耻，犹未雪。臣子恨，何时灭！\n驾长车，踏破贺兰山缺。\n壮志饥餐胡虏肉，笑谈渴饮匈奴血。\n待从头、收拾旧山河，朝天阙。","爱国,豪放,战争"),
    ("过零丁洋","文天祥","宋","辛苦遭逢起一经，干戈寥落四周星。\n山河破碎风飘絮，身世浮沉雨打萍。\n惶恐滩头说惶恐，零丁洋里叹零丁。\n人生自古谁无死？留取丹心照汗青。","爱国,就义,励志"),
    ("爱莲说","周敦颐","宋","水陆草木之花，可爱者甚蕃。\n晋陶渊明独爱菊。自李唐来，世人甚爱牡丹。\n予独爱莲之出淤泥而不染，濯清涟而不妖，中通外直，不蔓不枝，香远益清，亭亭净植，可远观而不可亵玩焉。","咏物,哲理"),
    ("陋室铭","刘禹锡","唐","山不在高，有仙则名。水不在深，有龙则灵。\n斯是陋室，惟吾德馨。\n苔痕上阶绿，草色入帘青。\n谈笑有鸿儒，往来无白丁。\n可以调素琴，阅金经。\n无丝竹之乱耳，无案牍之劳形。\n南阳诸葛庐，西蜀子云亭。\n孔子云：何陋之有？","隐逸,哲理"),
    ("天净沙·秋思","马致远","元","枯藤老树昏鸦，小桥流水人家，古道西风瘦马。\n夕阳西下，断肠人在天涯。","羁旅,悲秋,元曲"),
]

for title, poet, dynasty, content, tags in FAMOUS:
    key = f"{poet}|{title}"
    if key not in seen:
        db.execute("INSERT INTO poems (title, poet, dynasty, content, tags) VALUES (?,?,?,?,?)",
                   (title, poet, dynasty, content, tags))
        seen.add(key)
        total += 1

db.commit()

# 重建 FTS
print("Rebuilding FTS index...")
db.execute("INSERT INTO poems_fts(poems_fts) VALUES('rebuild')")
db.commit()

print(f"\nDone: {total} poems total")
db.close()
