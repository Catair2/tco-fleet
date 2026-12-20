FROM python:3.12-slim

LABEL org.opencontainers.image.source="https://github.com/Catair2/tco-fleet"
LABEL org.opencontainers.image.description="Django application for fleet total cost of ownership"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system app && adduser --system --ingroup app app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend ./backend
COPY frontend ./frontend
RUN mkdir -p /app/backend/staticfiles /app/backend/media \
    && DJANGO_SECRET_KEY=build-only DJANGO_DEBUG=0 python backend/manage.py collectstatic --noinput \
    && chown -R app:app /app

USER app
WORKDIR /app/backend
EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2 --timeout 60 --access-logfile - --error-logfile -"]
