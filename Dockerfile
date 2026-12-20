FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /app
RUN groupadd --system ecosort && useradd --system --gid ecosort --create-home ecosort
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
USER ecosort
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 1 --timeout 120 --access-logfile - --error-logfile - cloud_wsgi:app"]
