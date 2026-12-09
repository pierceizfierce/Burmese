# Interview guide

## 60-second explanation

I built a read-only Python Kubernetes network diagnostic tool that uses the same Kubernetes API across AKS and GKE. It requires an explicit context and namespace to reduce mistakes, checks node and pod readiness, correlates Services with EndpointSlices, verifies DNS component readiness and inventories network policies. It returns actionable findings and machine-readable JSON, including UNKNOWN when permissions or API access fail. I separated API collection from diagnostic rules so I could test it offline without credentials or cloud spend.

## Walk through the demo

Run: python diagnose.py --demo --namespace demo

The demo web pod and its backend pass. The API pod is Running but not Ready; its service advertises no ready backends. This supports a hypothesis that readiness or backend membership is involved. It does not establish why readiness failed. Check probes, workload events, service selectors, target ports and application listening behavior next. DNS readiness passes in the mock, but actual name resolution has not been tested.

## Questions you should be able to answer

**Why not just use kubectl?**  
kubectl is valuable for interactive diagnosis. This tool automates repeatable checks, correlates resource data, produces structured output and separates missing permissions from faults.

**How do you avoid operating on the wrong cluster?**  
Live mode requires an explicit context and namespace. The SDK builds a dedicated API client and does not persist kubeconfig changes. The DNS namespace and cluster-scoped node inventory are explicit exceptions.

**What is an EndpointSlice?**  
A scalable representation of service backends and their conditions. Join slices to the service by kubernetes.io/service-name inside the same namespace. A service can have many slices, and not every endpoint is ready.

**Why is Running not enough?**  
A running pod can fail readiness checks and be excluded from normal service routing. A completed batch job should not automatically generate the same warning.

**How does this differ between AKS and GKE?**  
The Kubernetes resource API is portable; authentication, permissions, CNI, cloud networking and DNS implementations can differ. Investigate the actual cluster configuration rather than assuming a vendor default.

**Does a NetworkPolicy prove packets are blocked?**  
No. Policies are additive; selected pods become isolated by direction, and enforcement depends on the networking implementation. Inventory is a starting point. Source egress and destination ingress both matter.

**Why not run a DNS lookup?**  
The current scope is API-only and read-only. A real workload DNS lookup or probe is a separate authorized test. Ready DNS pods and endpoints do not guarantee DNS resolution.

**How do you handle scale and errors?**  
List pagination handles large inventories. Read timeouts limit each request. Permission failures produce UNKNOWN and independent checks continue.

**What tests did you write?**  
Offline unit tests cover the mixed-health demo, slice conditions and service association, missing access, completed pods, ExternalName, pagination, report creation, required context and missing DNS components.

**What would you improve next?**  
Add integration tests on a disposable cluster, version-specific client testing, schema validation, stricter error classification, per-resource timing, and optional authorized connectivity probes. Do not present these as already implemented.

## Be honest about validation

The included tests exercise synthetic data and mocked API calls. Live AKS/GKE behavior has not been tested. Explain the implementation rather than claiming production deployment or a proven root cause.
