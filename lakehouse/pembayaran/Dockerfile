FROM python:3.13-slim-trixie
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 1000 --no-create-home pengirim
COPY *.py ./
USER pengirim
CMD ["python", "-u", "kirim.py"]
