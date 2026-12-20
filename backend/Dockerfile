FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app/backend
# libgl is not needed: the headless OpenCV build is used.
COPY backend/requirements ./requirements
RUN pip install --no-cache-dir -r requirements/prod.txt
COPY scripts /app/scripts
COPY backend/ .
# Models are downloaded at build time so containers start offline and identically every time.
RUN python /app/scripts/download_models.py
RUN useradd -r -u 10001 facelock && mkdir -p keys && chown -R facelock /app
USER facelock
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 60"]
