FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 appuser

# 只放執行網站與重建 SOP 索引所需的自製程式及範例。
COPY --chown=appuser:appuser app/ ./app/
COPY --chown=appuser:appuser sops/ ./sops/
COPY --chown=appuser:appuser samples/ ./samples/
COPY --chown=appuser:appuser main.py rag.py settings.json rag_policy.json ./
COPY --chown=appuser:appuser .streamlit/config.toml ./.streamlit/config.toml

USER appuser
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3).read()"
CMD ["python", "-m", "streamlit", "run", "main.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--server.fileWatcherType=none"]
