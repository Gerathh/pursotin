FROM debian:13-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3-flask python3-paho-mqtt python3-waitress mosquitto mosquitto-clients openssl sqlite3 && rm -rf /var/lib/apt/lists/*
RUN useradd --system --uid 976 --no-create-home pursotin
WORKDIR /opt/pursotin/tilataulu
COPY tilataulu/ ./
COPY images/pursotinlogo.png ../images/pursotinlogo.png
COPY containers/ /opt/pursotin/containers/
CMD ["python3","tilataulu.py"]
