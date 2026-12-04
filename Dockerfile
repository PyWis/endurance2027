# Endurance 2027 - immagine di produzione (Flask + gunicorn)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=Europe/Rome

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# utente senza privilegi; instance/ (database, backup) e uploads/ sono volumi persistenti
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /app/instance/backups /app/app/static/uploads \
    && chmod +x /app/docker/*.sh \
    && chown -R app:app /app/instance /app/app/static/uploads
USER app

VOLUME ["/app/instance", "/app/app/static/uploads"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/robots.txt', timeout=4)" || exit 1

# Un solo processo con più thread: SQLite e il limite tentativi di login restano coerenti
CMD ["gunicorn", "-w", "1", "--threads", "8", "-b", "0.0.0.0:8000", \
     "--access-logfile", "-", "--forwarded-allow-ips", "*", "run:app"]
