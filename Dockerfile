ARG PYTHON_VERSION=3.11-slim
FROM python:${PYTHON_VERSION}
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev gcc libjpeg-dev zlib1g-dev
RUN mkdir -p /code
WORKDIR /code
COPY requirements.txt /tmp/requirements.txt
RUN set -ex && pip install --upgrade pip && pip install -r /tmp/requirements.txt
COPY . /code
RUN python manage.py collectstatic --noinput || true
EXPOSE 8000
CMD ["gunicorn","--bind",":8000","--workers","2","myportfolio.wsgi"]
