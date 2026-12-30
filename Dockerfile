FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml README.md LICENSE server.py ./
RUN pip install --no-cache-dir httpx beautifulsoup4 markdownify
ENTRYPOINT ["python3", "-u", "/app/server.py"]
