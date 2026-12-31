FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir --only-binary=:all: "PyJWT[crypto]>=2.10.1,<3"
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HIVE_ACCESS=required
COPY access_gate.py app.py engine.py index.html .gitignore ./
USER 21787:21787
CMD ["python", "app.py"]
