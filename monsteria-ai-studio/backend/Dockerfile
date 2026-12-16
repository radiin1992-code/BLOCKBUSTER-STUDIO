FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends blender python3-numpy && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY blender ./blender
COPY tests ./tests
RUN python -m compileall -q app blender tests && python -m unittest discover -s tests -v && python tests/smoke_blender.py
ENV BLENDER_BIN=blender MONSTERIA_DATA=/data PORT=8000 PYTHONPATH=/usr/lib/python3/dist-packages
RUN mkdir -p /data
EXPOSE 8000
CMD ["sh","-c","uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
