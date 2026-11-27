# Part 2: SeaweedFS and RabbitMQ

A photo lands in SeaweedFS, SeaweedFS's filer sends an event to RabbitMQ, KEDA
scales a Python worker from 0 to 3 on the queue's length, and back to 0 when it's
empty.

```
manifests/
  kind-config.yaml   3-node kind cluster (same as part 1)
  rabbitmq.yaml      RabbitMQ 4.4.1 with the management UI
  seaweedfs.yaml     SeaweedFS 4.55_full, all-in-one, notifications to RabbitMQ
  worker.yaml        the worker Deployment, its KEDA ScaledObject and credentials
scripts/
  setup_queue.py     declares the exchange, the queue and the binding
worker/
  worker.py          consumes the events, decodes SeaweedFS's protobuf
  Dockerfile         generates filer_pb2.py from filer.proto, then the worker image
  filer.proto        copied from SeaweedFS 4.55 (weed/pb/filer.proto)
images/              screenshots used in the post
```

## Run it

From this folder:

Tested on 2026-11-27 with kind 0.33.0 (Kubernetes 1.37.0), KEDA 2.21.1 and Python 3.13.

```bash
kind create cluster --config manifests/kind-config.yaml
helm repo add kedacore https://kedacore.github.io/charts
helm install keda kedacore/keda --namespace keda --create-namespace --version 2.21.1

kubectl apply -f manifests/rabbitmq.yaml
kubectl wait --for=condition=ready pod -l app=rabbitmq --timeout=180s
kubectl port-forward svc/rabbitmq 5672:5672 15672:15672   # in its own terminal

python3 -m venv .venv && .venv/bin/pip install -r scripts/requirements.txt
.venv/bin/python scripts/setup_queue.py

kubectl apply -f manifests/seaweedfs.yaml
kubectl wait --for=condition=ready pod -l app=seaweedfs --timeout=180s
kubectl port-forward svc/seaweedfs 8333:8333               # in its own terminal

export AWS_ACCESS_KEY_ID=any AWS_SECRET_ACCESS_KEY=any AWS_DEFAULT_REGION=us-east-1
aws --endpoint-url=http://localhost:8333 s3api create-bucket --bucket photos

docker build -t photo-worker:v1 worker/
kind load docker-image photo-worker:v1
kubectl apply -f manifests/worker.yaml

aws --endpoint-url=http://localhost:8333 s3 cp ~/Pictures/some-photo.jpg s3://photos/uploads/
kubectl get pods -l app=photo-worker -w
```

The worker sleeps `WORK_SECONDS` (default 5) per photo as a stand-in for real
work, so the scaling is visible. Clean up with `kind delete cluster`.

## Third-party files

`worker/filer.proto` is part of [SeaweedFS](https://github.com/seaweedfs/seaweedfs),
licensed under the Apache License 2.0.
