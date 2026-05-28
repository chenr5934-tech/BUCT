# 诗境 — Docker 镜像
FROM python:3.12-slim

WORKDIR /app

# 依赖
COPY requirements.txt .
RUN pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 应用代码
COPY app.py .
COPY engine/ engine/
COPY prompts/ prompts/
COPY static/ static/
COPY output/ output/

# 确保 output 目录可写
RUN mkdir -p output

EXPOSE 5000

# 禁用付费 API，纯本地运行
ENV DISABLE_SEEDREAM=1
ENV FLASK_DEBUG=0

CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "--timeout", "120", "app:app"]
