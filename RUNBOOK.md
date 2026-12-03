# Tiny HTTP Service Runbook

## Page: service unavailable for two minutes

Configure an external HTTP monitor to request `/healthz` through the same
Service/host path clients use every 15 seconds, with a five-second timeout.
Page when every attempt for two consecutive minutes times out, fails to connect,
returns a non-200 status, or returns JSON other than `{"status":"ok"}`.
Resolve after two consecutive successful checks.

Why page: sustained failure means clients cannot reach this service, including
`/time`. Two minutes filters short restarts and network blips. Probe each pod
with Kubernetes readiness/liveness checks as well; an external monitor verifies
the client path. Monitoring infrastructure is not bundled with this tiny app.

## Troubleshoot Compose

1. Confirm the failure from the host:
   `curl --fail --show-error --max-time 5 http://localhost:8000/healthz`.
2. Check `docker compose ps -a` and `docker compose logs --tail=100 app`.
   Look for startup exceptions, port 8000 conflicts, and repeated restarts.
3. Check healthcheck output:
   `docker inspect --format '{{json .State.Health}}' "$(docker compose ps -q app)"`.
   If the host request fails but the container check succeeds, inspect the port
   mapping, firewall, and Docker networking.
4. After fixing the cause, run `make up` to rebuild/recreate, or
   `docker compose restart app` for a stuck process. Health status alone does
   not trigger Compose restarts.
5. Run `make health`, curl `/time`, and confirm `docker compose ps` is healthy.

## Troubleshoot Kubernetes

1. Confirm the intended context with `kubectl config current-context`, then run
   `kubectl get deployment,pods,service -l app=tiny-http -o wide`.
2. Run `kubectl describe pods -l app=tiny-http` and
   `kubectl logs -l app=tiny-http --all-containers=true --tail=100 --prefix`.
   For a restarted pod, inspect `kubectl logs <pod-name> --previous`.
3. Inspect `kubectl get events --sort-by=.lastTimestamp`:
   `ImagePullBackOff` suggests a missing image/tag; `Pending` suggests insufficient
   resources (a rollout needs capacity for a third pod); `OOMKilled` suggests
   the memory limit is too small or the process is leaking memory. Fix the cause
   before changing limits or restarting pods.
4. Check ready backends:
   `kubectl get endpointslices -l kubernetes.io/service-name=tiny-http -o yaml`.
   If no endpoints are ready, investigate readiness failures, pod logs, and
   matching Service/Deployment labels. To isolate NodePort networking, use
   `kubectl port-forward service/tiny-http 8000:8000` and curl `/healthz` locally.
5. If an update caused the incident, run
   `kubectl rollout undo deployment/tiny-http`, then
   `kubectl rollout status deployment/tiny-http --timeout=120s`.
6. Confirm two ready replicas and successful `/healthz` and `/time` responses
   through the original client URL. Record the cause and corrective action.
