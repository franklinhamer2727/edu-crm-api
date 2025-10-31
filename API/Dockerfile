FROM python:3.12-slim

WORKDIR /app

# Primero requirements para caché
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && rm -f /tmp/requirements.txt

# Luego todo el código del contexto (la carpeta API)
COPY . /app

ENV PYTHONUNBUFFERED=1
