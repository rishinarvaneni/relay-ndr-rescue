FROM node:22-slim AS web
WORKDIR /build
COPY web/package*.json ./
RUN npm ci
COPY web/ .
RUN npm run build
FROM python:3.13-slim
WORKDIR /relay
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -r -u 10001 relay && mkdir /data && chown relay /data
COPY app/ app/
COPY --from=web /build/dist web/dist
ENV DATA_DIR=/data PYTHONUNBUFFERED=1
USER relay
EXPOSE 8000
CMD ["sh","-c","exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
