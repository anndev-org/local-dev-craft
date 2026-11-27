# --- Stage 1: generate the protobuf classes from SeaweedFS's filer.proto ---
FROM python:3.13.13-slim-trixie AS proto
WORKDIR /build
COPY requirements-build.txt filer.proto ./
RUN pip install --no-cache-dir -r requirements-build.txt \
 && python -m grpc_tools.protoc -I. --python_out=. filer.proto

# --- Stage 2: the worker ---
FROM python:3.13.13-slim-trixie
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=proto /build/filer_pb2.py .
COPY worker.py .
ENV PYTHONUNBUFFERED=1
USER nobody
CMD ["python", "worker.py"]
