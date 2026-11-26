FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN useradd --create-home --shell /bin/sh gridshield

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /app/requirements.txt

COPY manage.py /app/manage.py
COPY gridshield /app/gridshield
COPY apps /app/apps
COPY templates /app/templates
COPY static /app/static
COPY datasets /app/datasets

RUN mkdir -p /app/datasets/models /app/staticfiles \
    && chown -R gridshield:gridshield /app

USER gridshield

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/', timeout=4).read()"]

CMD ["gunicorn", "gridshield.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", "--access-logfile", "-", "--error-logfile", "-"]
