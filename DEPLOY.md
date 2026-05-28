# 诗境 — 公开部署指南

## 方式一：Docker 一键部署（推荐）

```bash
# 1. 构建镜像
docker build -t shijing .

# 2. 启动（搜索功能完整，AI 创作需额外配置 Ollama）
docker run -d -p 5000:5000 --name shijing --restart unless-stopped shijing

# 3. 访问
# http://你的服务器IP:5000
```

## 方式二：云平台免费部署

### Railway.app（免费额度）
1. 将项目推送到 GitHub
2. 在 railway.app 导入 GitHub 仓库
3. 设置启动命令：`gunicorn -w 2 -b 0.0.0.0:$PORT --timeout 120 app:app`
4. 自动分配公网域名

### Render.com（免费额度）
1. 创建 Web Service
2. 选择 Docker 部署或 Python 环境
3. 启动命令同上
4. 获得 `.onrender.com` 域名

## 方式三：VPS 部署

```bash
# 阿里云/腾讯云轻量服务器（~¥50/月，2核2G）

# SSH 登录后：
apt update && apt install -y python3-pip git
git clone <你的仓库> /opt/shijing
cd /opt/shijing
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 生产启动
gunicorn -w 2 -b 0.0.0.0:5000 --timeout 120 --daemon app:app

# 配置 Nginx 反向代理 + HTTPS（可选）
# 使用 Let's Encrypt 免费证书
```

## 功能说明

| 功能 | 仅部署后端 | 部署后端 + Ollama |
|---|---|---|
| 38 万首诗词检索 | ✅ | ✅ |
| 全文搜索 + 高亮 | ✅ | ✅ |
| 诗人/标签浏览 | ✅ | ✅ |
| 离线模式 | ✅ | ✅ |
| TTS 朗读 | ✅ (浏览器原生) | ✅ |
| AI 原创诗词 | ❌ | ✅ |
| 译文赏析生成 | ❌ | ✅ |
| AI 绘画 | ❌ (需 Seedream API) | ❌ (需 Seedream API) |

## 费用说明

| 资源 | 公开部署时 |
|---|---|
| 诗词检索 | ✅ 完全免费，本地 SQLite |
| AI 绘画 | ❌ 已默认禁用（`DISABLE_SEEDREAM=1`），使用算法水墨画代替 |
| AI 原创诗词 | ❌ 需部署 Ollama 才可用 |
| TTS 朗读 | ✅ 浏览器原生，不消耗任何额度 |
| 服务器 | 免费平台（Railway/Render）或 VPS 月费 |

**公开部署不会消耗你的火山引擎 API 额度。**

## 如需开启 AI 绘画

设置环境变量 `DISABLE_SEEDREAM=0`，并确保服务器有 `~/.volcengine/config.json`。

## 注意事项

- 首次启动会自动生成 174MB 数据库文件
- 浏览器 TTS 使用系统自带语音引擎，无需后端
