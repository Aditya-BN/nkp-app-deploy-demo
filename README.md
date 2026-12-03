# App Deployment Demo on NKP `workload01`

A hand-typed demo that takes a two-tier app (web + PostgreSQL) from one bare Pod to a hardened
configuration on Nutanix storage via Nutanix CSI Driver (ngueeeng). There is no deploy script on purpose.

> **Status:** all 33 runbook steps passed from an empty
> namespace (`evidence/06-full-rehearsal.txt`). The demo was then removed, so `guestbook` and
> `guestbook-helm` do not exist on the cluster until you run it.

## Layout

```
app/          application, schema, production Dockerfile
manifests/    YAML by level (level1 to level5-production, extras)
helm/         the same app as a Helm chart
evidence/     raw test output, including failed first attempts
```


## Real vs staged

- **Real:** every object runs on workload01, on a real Nutanix volume, through the real NKP Traefik. Real mint

## Verified vs unconfirmed

- **Verified live:** Levels 1 to 5, NodePort, Traefik with TLS, ingress-nginx, Istio gateway and canary, rolling
  update (407/407 HTTP 200), NetworkPolicy, Pod Security, PDB, HPA, CSI snapshot and restore, online volume expansion, Helm.
