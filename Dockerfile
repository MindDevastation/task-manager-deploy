FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /data /app/staticfiles \
    && chown -R appuser:appuser /data /app/staticfiles \
    && chmod +x /app/entrypoint.sh
USER appuser
ENV DJANGO_SETTINGS_MODULE=core.settings.prod DB_SQLITE_PATH=/data/db.sqlite3
EXPOSE 5005
ENTRYPOINT ["/app/entrypoint.sh"]
