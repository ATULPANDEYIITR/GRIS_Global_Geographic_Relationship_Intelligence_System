FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GRIS_HOST=0.0.0.0 \
    GRIS_PORT=8765 \
    GRIS_DATA_FILE=/data/workspace.json

WORKDIR /app
RUN addgroup --system gris && adduser --system --ingroup gris --home /app gris
COPY --chown=gris:gris gris ./gris
COPY --chown=gris:gris static ./static
COPY --chown=gris:gris main.py ./main.py
RUN mkdir -p /data && chown gris:gris /data
USER gris
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8765/api/health', timeout=2)"
CMD ["python", "-m", "gris"]
