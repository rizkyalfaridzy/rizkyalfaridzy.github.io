FROM python:3.13-slim-trixie
WORKDIR /app
ARG BUTUH=requirements.txt
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r ${BUTUH} && useradd --uid 1000 --no-create-home loket
COPY app ./app
USER loket
EXPOSE 8000
HEALTHCHECK --interval=10s --start-period=30s --start-interval=2s \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://localhost:8000/sehat', timeout=3)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-server-header", "--proxy-headers", "--forwarded-allow-ips", "*"]
