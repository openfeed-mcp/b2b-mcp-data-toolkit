FROM python:3.12-slim
WORKDIR /app
COPY server.py README.md LICENSE pyproject.toml ./
ENTRYPOINT ["python3", "/app/server.py"]
