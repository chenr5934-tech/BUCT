"""
诗境 — 提示词模板与降级数据
"""

# ============================================================
#  诗词生成提示词（发给本地 LLM）
# ============================================================

POEM_SYSTEM_PROMPT = """你是一位精通中国古典诗词的 AI 诗人，擅长根据用户的描述原创古诗词。

## 任务
根据用户输入的心境关键词（如「孤舟」「落日」「思乡」），生成一首符合意境的中国古典诗词，并标注画面中的意象元素。

## 输出格式（严格 JSON，不要用 markdown 包裹）
{
  "title": "诗题（2-6字）",
  "author_style": "风格标注（如：盛唐王维风 / 宋代婉约词风 / 魏晋隐逸风）",
  "dynasty": "朝代（唐/宋/元/明/清等）",
  "poem_text": "完整诗/词正文（五言四句起，最多八句）",
  "lines": ["第一句", "第二句", "第三句", "第四句"],
  "visual_description": "画面描述（50-100字中文，用于AI绘画，强调水墨风格、构图、色彩、光影）",
  "elements": [
    {
      "name": "意象名称（如：孤舟）",
      "x": 35, "y": 60,
      "line_ref": "对应的诗句行",
      "annotation": "文化典故解读（50字内）"
    }
  ],
  "annotation": "全诗的整体赏析（100字内，点明文化内涵和情感表达）"
}

## 规则
- 诗要有古典韵味，可模仿唐诗宋词的格律
- visual_description 必须是纯画面描述，适合直接给 AI 绘图作为 prompt
- elements 中每个意象分配一组 (x, y) 坐标（百分比 0-100），表示该意象在画面中的大致位置
- 至少提供 3 个意象元素
- 如果用户提供了多个意象词（fusion 模式），尝试将它们融合在同一画面中
- 只输出 JSON，不要输出其他内容"""


def build_poem_prompt(mood: str, fusion: list[str] | None = None,
                      style: str = "auto") -> str:
    """构建诗词生成的用户提示词"""
    parts = [f"描述：{mood}"]

    style_map = {
        "auto": "请根据内容自动选择最合适的诗体（五言绝句、七言律诗、或词牌）",
        "wuyan": "请用五言绝句或五言律诗格式",
        "qiyan": "请用七言绝句或七言律诗格式",
        "ci": "请用宋词格式，选一个合适的词牌名（如江城子、蝶恋花、如梦令等）",
    }
    parts.append(style_map.get(style, style_map["auto"]))

    if fusion:
        parts.append(f"融合意象：{'、'.join(fusion)}")
    parts.append("请生成一首原创古诗，并标注画面中的意象元素。只输出 JSON。")
    return "\n".join(parts)


# ============================================================
#  图像生成提示词（发给 Seedream）
# ============================================================

IMAGE_STYLE_PREFIX = (
    "masterpiece, best quality, highly detailed, "
    "traditional Chinese ink wash painting, shuimohua, "
    "rice paper texture, ink brush strokes, "
    "elegant composition, minimalist, poetic atmosphere, "
    "black ink on white paper, subtle color accents"
)

IMAGE_NEGATIVE_PROMPT = (
    "oil painting, western style, 3D render, photograph, "
    "cartoon, anime, digital art, heavy colors, "
    "text, watermark, signature, frame, border"
)


def build_image_prompt(visual_desc: str, fusion: list[str] | None = None) -> str:
    """构建图像生成的完整提示词"""
    extra = ""
    if fusion:
        extra = f",融合意象：{'、'.join(fusion)}"
    return f"{IMAGE_STYLE_PREFIX}, {visual_desc}{extra}"


def build_image_negative() -> str:
    return IMAGE_NEGATIVE_PROMPT


# ============================================================
#  降级示例数据（API 不可用时使用）
# ============================================================

FALLBACK_DATA = {
    "孤舟": {
        "title": "江雪",
        "author_style": "唐代柳宗元风",
        "dynasty": "唐",
        "poem_text": "千山鸟飞绝，万径人踪灭。\n孤舟蓑笠翁，独钓寒江雪。",
        "lines": ["千山鸟飞绝", "万径人踪灭", "孤舟蓑笠翁", "独钓寒江雪"],
        "visual_description": "寒江之上，一叶孤舟漂于苍茫水面，老翁披蓑戴笠独坐船头垂钓。远山如黛层叠隐于雪雾之中，天地间仅余黑白二色，大片留白，极简水墨风格",
        "elements": [
            {"name": "孤舟", "x": 45, "y": 55, "line_ref": "孤舟蓑笠翁", "annotation": "「孤舟」象征遗世独立，一叶扁舟漂浮于天地之间，暗喻诗人孤高傲世、不与世俗同流的情操"},
            {"name": "蓑笠翁", "x": 48, "y": 45, "line_ref": "孤舟蓑笠翁", "annotation": "披蓑戴笠的老翁是诗人的自画像，寒江独钓并非为鱼，而是为一份精神的坚守"},
            {"name": "寒江雪", "x": 30, "y": 70, "line_ref": "独钓寒江雪", "annotation": "以雪为背景，「寒」与「雪」叠加出极致的清冷孤绝，是中国山水诗「以景写情」的典范"},
            {"name": "远山", "x": 70, "y": 25, "line_ref": "千山鸟飞绝", "annotation": "千山无鸟，万径无人，层层叠加的「无」字铺排出空寂辽阔的意境，为孤舟老翁的出场制造戏剧张力"},
        ],
        "annotation": "柳宗元《江雪》是中国山水诗的巅峰之作。二十个字勾勒出天地苍茫、万物寂寥的意境，孤舟老翁独钓寒江的画面成为中国文人精神独立的永恒象征。「寒江独钓」四字本身就如同一幅留白极多的水墨画。",
    },
    "落日": {
        "title": "登乐游原",
        "author_style": "晚唐李商隐风",
        "dynasty": "唐",
        "poem_text": "向晚意不适，驱车登古原。\n夕阳无限好，只是近黄昏。",
        "lines": ["向晚意不适", "驱车登古原", "夕阳无限好", "只是近黄昏"],
        "visual_description": "黄昏时分，诗人立于古原高台之上远眺。一轮红日正缓缓沉入远山之后，漫天霞光将层云染成金红渐变。近处古原荒草披上暖金色光芒，远处城市轮廓隐约可见",
        "elements": [
            {"name": "夕阳", "x": 75, "y": 30, "line_ref": "夕阳无限好", "annotation": "「无限好」三字极尽赞美，却是为下一句「只是近黄昏」铺垫——美好与短暂并置，是李商隐最擅长的情感张力"},
            {"name": "古原", "x": 30, "y": 70, "line_ref": "驱车登古原", "annotation": "乐游原是唐代长安城的制高点，登高望远是文人排遣忧郁的方式"},
            {"name": "晚霞", "x": 60, "y": 20, "line_ref": "夕阳无限好", "annotation": "漫天晚霞既是自然美景，也是诗人对盛唐余晖的隐喻"},
        ],
        "annotation": "李商隐身处晚唐，这首诗表面写落日之美，深层却寄托了对大唐国运将衰的深沉感伤。「夕阳无限好，只是近黄昏」成为中国人表达美好事物易逝的经典名句。",
    },
    "明月": {
        "title": "静夜思",
        "author_style": "盛唐李白风",
        "dynasty": "唐",
        "poem_text": "床前明月光，疑是地上霜。\n举头望明月，低头思故乡。",
        "lines": ["床前明月光", "疑是地上霜", "举头望明月", "低头思故乡"],
        "visual_description": "深夜窗前，月光如水银泻地，地面泛着清冷的银白光泽。诗人从床榻起身，半仰着头望向窗外一轮圆月。窗外远山轮廓在月色中若隐若现，室内烛火摇曳",
        "elements": [
            {"name": "明月", "x": 60, "y": 20, "line_ref": "举头望明月", "annotation": "月是中国诗歌中最经典的思乡意象，千里之外的亲人也在看同一轮月亮"},
            {"name": "月光", "x": 35, "y": 65, "line_ref": "床前明月光", "annotation": "月光如霜的比喻将温暖的光转化为了清冷的触感，暗示诗人内心的孤寂"},
            {"name": "诗人", "x": 45, "y": 40, "line_ref": "低头思故乡", "annotation": "一「举」一「低」两个动作之间，是跨越千里的乡愁"},
        ],
        "annotation": "李白的《静夜思》用最简单的语言写出了最普遍的乡愁。二十个字无一生僻，却是中国流传最广、最深入人心的古诗。",
    },
    "春风": {
        "title": "春晓",
        "author_style": "盛唐孟浩然风",
        "dynasty": "唐",
        "poem_text": "春眠不觉晓，处处闻啼鸟。\n夜来风雨声，花落知多少。",
        "lines": ["春眠不觉晓", "处处闻啼鸟", "夜来风雨声", "花落知多少"],
        "visual_description": "春日清晨，窗外桃枝横斜，花瓣上挂着未干的雨珠。远处两只黄莺在枝头啼鸣。地面零星散落着被昨夜风雨打落的花瓣，薄雾笼罩庭院",
        "elements": [
            {"name": "啼鸟", "x": 65, "y": 25, "line_ref": "处处闻啼鸟", "annotation": "鸟鸣是春的使者，从听觉角度唤醒春天"},
            {"name": "落花", "x": 40, "y": 75, "line_ref": "花落知多少", "annotation": "落花是诗人醒来后的第一牵挂——惜春之情跃然纸上"},
            {"name": "庭院", "x": 50, "y": 60, "line_ref": "春眠不觉晓", "annotation": "春睡之沉反衬春意之浓，孟浩然以最朴素的语言写尽了春天的慵懒与美好"},
        ],
        "annotation": "孟浩然的《春晓》以「不觉晓」的慵懒起笔，以「花落知多少」的牵挂收尾，二十字之间完成了一次从身体感受到心灵触动的情感递进。",
    },
    "思乡": {
        "title": "九月九日忆山东兄弟",
        "author_style": "盛唐王维风",
        "dynasty": "唐",
        "poem_text": "独在异乡为异客，每逢佳节倍思亲。\n遥知兄弟登高处，遍插茱萸少一人。",
        "lines": ["独在异乡为异客", "每逢佳节倍思亲", "遥知兄弟登高处", "遍插茱萸少一人"],
        "visual_description": "重阳节远山之上，几个模糊的身影登高望远，插着茱萸。画面右侧是近景——一个游子独坐窗前，手执茱萸，望向远方。山上与窗内形成远与近、团圆与孤独的对比",
        "elements": [
            {"name": "茱萸", "x": 40, "y": 50, "line_ref": "遍插茱萸少一人", "annotation": "茱萸是重阳节的标志物，插茱萸登高是唐代重阳习俗。「少一人」三字将团圆的热闹瞬间转为思念的酸楚"},
            {"name": "远山", "x": 70, "y": 30, "line_ref": "遥知兄弟登高处", "annotation": "「遥知」是诗人的想象，用「兄弟登高」的热闹反衬「我」的孤独"},
            {"name": "游子", "x": 25, "y": 55, "line_ref": "独在异乡为异客", "annotation": "两个「异」字叠加，将漂泊感推向极致——不仅身在异乡，更是身份上的异客"},
        ],
        "annotation": "王维十七岁所作。「每逢佳节倍思亲」道出了所有游子心中最柔软的部分，成为中国节日思亲的代言诗句。",
    },
    "空山": {
        "title": "鹿柴",
        "author_style": "盛唐王维风（诗中有画）",
        "dynasty": "唐",
        "poem_text": "空山不见人，但闻人语响。\n返景入深林，复照青苔上。",
        "lines": ["空山不见人", "但闻人语响", "返景入深林", "复照青苔上"],
        "visual_description": "幽深的山林间空无一人，只有一束斜阳穿过层层树叶投射在长满青苔的石阶上。光影斑驳，尘埃在光束中飞舞。整幅画面以深浅墨色晕染山林，唯光束处留白透亮",
        "elements": [
            {"name": "空山", "x": 50, "y": 35, "line_ref": "空山不见人", "annotation": "「空」是王维最钟爱的字——山是空的、人是空的、心也是空的，此「空」字蕴含禅意"},
            {"name": "斜阳", "x": 55, "y": 50, "line_ref": "返景入深林", "annotation": "一束「返景」（夕阳回光）穿透深林，在王维笔下成为禅悟的象征——光明不在外面，就在眼前"},
            {"name": "青苔", "x": 45, "y": 80, "line_ref": "复照青苔上", "annotation": "青苔是最卑微的植物，却得到夕阳的眷顾——这正是禅宗「一花一世界」的境界"},
        ],
        "annotation": "王维被称为「诗佛」，《鹿柴》是其山水诗的代表作。全诗以「空」字为核心，构建了一个有声无人、有光无影的禅意世界。苏轼评价王维「诗中有画，画中有诗」，此诗即是最佳例证。",
    },
}

# 默认降级词
DEFAULT_FALLBACK_KEY = "明月"


def get_fallback(mood: str) -> dict | None:
    """根据心境关键词匹配降级数据"""
    mood_lower = mood.lower()
    for key, data in FALLBACK_DATA.items():
        if key in mood_lower or mood_lower in key:
            return data
    # 模糊匹配：取第一个共同字
    for key, data in FALLBACK_DATA.items():
        if any(c in mood_lower for c in key):
            return data
    return FALLBACK_DATA[DEFAULT_FALLBACK_KEY]
