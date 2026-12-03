# App Deployment Demo on NKP `workload01`

A hand-typed demo that takes a two-tier app (web + PostgreSQL) from one bare Pod to a hardened
configuration on Nutanix storage. There is no deploy script on purpose.

> **Status (2026-11-23, ~04:10 WIB / 2026-11-22 21:10 UTC):** all 33 runbook steps passed from an empty
> namespace (`evidence/06-full-rehearsal.txt`). The demo was then removed, so `guestbook` and
> `guestbook-helm` do not exist on the cluster until you run it.

## Deliverables

| File | Use |
|---|---|
| `DOCS/NKP_App_Deployment_Guide.docx` / `.pdf` | Full guide with line-by-line YAML, runbook and objections |
| `DOCS/NKP_App_Deployment_Deck.pptx` / `.pdf` | Slides with speaker notes |
| `DOCS/NKP_App_Deployment_Presenter_Notes_Phone.pdf` | Phone-sized notes to read before presenting |

## Layout

```
app/          application, schema, production Dockerfile
manifests/    YAML by level (level1 to level5-production, extras)
helm/         the same app as a Helm chart
evidence/     raw test output, including failed first attempts
DOCS/         deliverables; DOCS/src holds the sources and build scripts
```

Edit YAML in `DOCS/src/annotated.txt`, then run `python3 DOCS/src/split_manifests.py`. That file is the
single source for both the manifests and the line-by-line tables.

## Real vs staged

- **Real:** every object runs on workload01, on a real Nutanix volume, through the real NKP Traefik and Istio.
- **Staged:** the failures are deliberate. The LoadBalancer manifest requests a full pool so it stays `Pending`.
- **Demo shortcuts:** the driver is installed by `pip` at Pod start, hostnames use nip.io, and the database is a single Pod.

## Verified vs unconfirmed

- **Verified live:** Levels 1 to 5, NodePort, Traefik with TLS, ingress-nginx, Istio gateway and canary, rolling
  update (407/407 HTTP 200), NetworkPolicy, Pod Security, PDB, HPA, CSI snapshot and restore, online volume expansion, Helm.
- **Not working:** Gateway API with Traefik (stuck at `Waiting for controller`) and with Istio (the Gateway must sit in the
  platform namespace). The Traefik cause is unconfirmed.
- **MetalLB:** `10.12.135.171` worked from the bastion (`evidence/08-metallb-working.txt`) and is marked safe for the demo by Aditya
  (2026-11-23). It lives in the `guestbook-demo` pool with auto-assign off. Use `manifests/level4-expose/loadbalancer-working.yaml`.
- **Not tested:** hard worker failure, access from a presenter laptop or phones.

## Platform findings (not changed)

- MetalLB `.168-.170` are unallocated but answer ping and ARP as other VMs. A new auto-assigned LoadBalancer could collide with them.
- Velero is failing: secret `dkp-velero` is missing.
- External Secrets store `vault-cluster-backend` reports `InvalidProviderConfig`.
- ingress-nginx is retired upstream (March 2026) and still serves apps here.
- The cluster has a single control-plane node.

## Change log on the cluster

- Created and removed namespaces `guestbook` and `guestbook-helm`, including their PVCs and one CSI snapshot.
- During the first test attempt (~2026-11-22 20:10 UTC / 2026-11-23 03:10 WIB), a script ran `kubectl cordon` then
  `kubectl uncordon` on worker `workload01-md-0-xbc6q-885gv-tsdmm`, a few moments apart. This was outside the intended scope.
  The node was confirmed schedulable right after, with no Pending Pods.
