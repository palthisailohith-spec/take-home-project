# Tiny HTTP Service

A small, stateless FastAPI service for a DevOps/SRE take-home. It logs requests
to stdout and exposes two JSON endpoints:

| Endpoint | Example response |
| --- | --- |
| `GET /healthz` | `{"status":"ok"}` |
| `GET /time` | `{"time":"2026-12-03T12:34:56.123456Z"}` |

`/time` uses the host clock, returns UTC in ISO 8601 format, and disables caching.

## Start and check

Prerequisites: Docker Engine or Docker Desktop with Compose v2+, Make, and curl.
Run every command from the repository root. Port 8000 must be free.

```sh
make up                       # Build, start, and wait for a healthy container
make health                   # {"status":"ok"}
curl --fail http://localhost:8000/time
docker compose ps             # app should show healthy
make logs                     # Follow logs; Ctrl-C stops following
```

## Tests

```sh
make test
```

This builds a separate Docker test stage and runs pytest for both endpoints,
including the timestamp's freshness and UTC offset. No host Python installation
or running service is needed. Production installs only FastAPI and Uvicorn;
HTTPX and pytest are installed only in the test stage. Direct dependency versions
are pinned; transitive versions are resolved by pip at build time.

For local Python development (Python 3.11+):

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

## Stop

```sh
make down
```

## Resilience

Compose restarts the process after a crash with `restart: unless-stopped`.
Its healthcheck detects an unresponsive app but does not automatically restart
an unhealthy container. Inspect `make logs` and use `docker compose restart app`
after diagnosing the cause. A single Compose replica can have downtime on restart
or replacement. Uvicorn receives SIGTERM directly and has 20 seconds to finish
requests within Compose's 30-second stop window. See [RUNBOOK.md](RUNBOOK.md)
for the paging alert and troubleshooting steps.

## Kubernetes with Minikube

Prerequisites: Minikube, kubectl, and Docker. Use a local Minikube context:

```sh
minikube start
kubectl config use-context minikube
minikube image build -t tiny-http:local .
kubectl apply -f k8s/
kubectl rollout status deployment/tiny-http --timeout=120s
kubectl get pods -l app=tiny-http
minikube service tiny-http --url
```

Curl the printed URL with `/healthz` or `/time` appended. On platforms where
Minikube opens a tunnel, leave that terminal running and curl from another
terminal. The NodePort is 30080. Alternatively, run
`kubectl port-forward service/tiny-http 8000:8000` and use `make health`
(stop Compose first to free port 8000).

After changing the code, build a new image tag and roll it out:

```sh
minikube image build -t tiny-http:v2 .
kubectl set image deployment/tiny-http app=tiny-http:v2
kubectl rollout status deployment/tiny-http --timeout=120s
# If the new version is broken:
kubectl rollout undo deployment/tiny-http
kubectl rollout status deployment/tiny-http --timeout=120s
```

Use a new tag for every release because `IfNotPresent` can reuse cached images.
For a remote cluster, push the image to a registry and update the manifest's
image reference before applying it.

The Deployment has two replicas. `maxUnavailable: 0` retains the desired
available replicas during a rollout; `maxSurge: 1` allows one replacement at a
time. A replacement must pass readiness and remain ready for five seconds before
an old replica is removed. The Service routes to ready pods. A five-second
pre-stop delay lets endpoint removal propagate, then Uvicorn drains requests
within the remaining termination window. This supports zero downtime for normal
rolling updates when the cluster has capacity for the extra pod and the new
version is healthy. It does not guarantee availability during node failures;
single-node Minikube remains a single point of failure.

## What I'd change with more time

- Run the k8s manifests on a real cluster and demo the zero-downtime rollout under live traffic, instead of only validating the manifests locally.
- Add a `/metrics` endpoint and scrape it with Prometheus, with an alert on health-check failures wired to the runbook.
- Add CI (GitHub Actions) to build the image, run the tests, and scan it before anything gets merged.

References: [Kubernetes Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/),
[Pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination),
[Minikube image builds](https://minikube.sigs.k8s.io/docs/handbook/pushing/#7-building-images-inside-of-minikube-using-local-source-code),
and [Minikube service access](https://minikube.sigs.k8s.io/docs/handbook/accessing/).

Remove the Kubernetes resources when finished:

```sh
kubectl delete -f k8s/
minikube stop
```
