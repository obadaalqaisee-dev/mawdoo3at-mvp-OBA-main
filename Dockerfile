FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=3000 DJANGO_DEBUG=false SQLITE_PATH=/data/db.sqlite3
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn==23.0.0
COPY . .
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput
RUN useradd app && mkdir /data && chown app /data
USER app
VOLUME /data
EXPOSE 3000
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py first_user && exec gunicorn config.wsgi --bind 0.0.0.0:${PORT} --workers 2 --timeout 60"]
