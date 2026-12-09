# GCP Cloud Network Auditor

A Python configuration-auditing CLI that inventories a Google Cloud project and evaluates network security and address-planning risks. It complements the GCP console by applying repeatable checks and correlating resources rather than simply displaying objects.

## Quick start (no cloud account)

Python 3.11+, standard library only for offline operations.

```shell
python audit.py --demo
python audit.py --demo --format json
python audit.py --input examples/demo-inventory.json --output report.json
python -m unittest discover -s tests -v
```

The mock data intentionally produces six findings and exit code 1. It uses invented names/private CIDRs and documentation IP addresses.

## Live read-only mode

Use an approved identity with Application Default Credentials (ADC), an enabled Compute Engine API, network access and permission to list resources in the target project. Do not create/download service account keys for this tool. If your organization permits user ADC, follow its approved gcloud authentication process. Workload identity or attached service accounts are alternatives.

```shell
python -m venv .venv
# Windows:
.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python audit.py --project YOUR_PROJECT_ID --format json --output report-live.json
```

The explicit project determines API paths, independent of the ADC default project. The tool accepts a project ID or number. It sends authenticated GET requests to fixed Compute Engine v1 REST endpoints using the compute.readonly OAuth scope. OAuth scopes are not a substitute for IAM authorization. No resource is created or changed. API quota and local credential refresh may still occur.

## Audit checks

| Check | Evidence | Severity |
|---|---|---|
| Public management | Enabled classic VPC ingress ALLOW from /0 IPv4 or IPv6 matching SSH TCP/22 or RDP TCP/3389 | High |
| Public all-protocol | Enabled any-source all-protocol ingress ALLOW | High |
| Address overlap | Primary/secondary IPv4 and available IPv6 prefix overlap across different identified VPCs | Medium |
| Subnet logging | Compute-managed flow log flag not enabled | Medium (review only) |
| External IP | Configured external IPv4 or IPv6 on any VM interface | Medium |
| Auto-mode VPC | Automatically created subnet ranges | Low |
| Routes and NAT | Destination, priority, next hop, Cloud Router NAT configuration | Inventory |
| Incomplete data | Failed lists, nonempty scope warnings, missing categories or invalid CIDRs/ports | Unknown |

Default routes, external IPs and overlapping isolated VPCs can be intentional. Findings are review candidates, not confirmed misconfigurations or proof of reachability.

## Architecture and code walkthrough

- collect_resource(): GET-only global and aggregated lists, page tokens, scope warnings; fixed API hostname prevents arbitrary URL selection.
- collect_live(): ADC authentication, retries handled by auth library where applicable, per-category isolation of collection failures.
- audit(): rules operate on the same dictionary structure whether collected from the API or read from a fixture.
- covers_port(): correctly considers individual ports, ranges, omitted TCP ports, numeric TCP protocol and all-protocol ALLOW.
- ipaddress.overlaps(): tests mathematical CIDR intersection; combinations avoids testing each pair twice.
- main(): explicit source mode, report writing and exit codes.

Read the comments in audit.py alongside INTERVIEW.md. Python's standard library is sufficient for all rule evaluation and offline tests.

## Offline input

A JSON object with six keys, each containing an array of Compute Engine v1 resource objects: networks, subnetworks, firewalls, routes, instances, routers. See examples/demo-inventory.json. Export resources using approved tools and normalize aggregated responses into arrays. Include an empty array only if the collection really succeeded and returned no resources. Missing categories become UNKNOWN. The tool does not verify provenance or freshness of an offline file; never pass an incomplete export as complete.

## Report and exit codes

JSON includes timestamp, project, mode, severity totals, selected inventory fields, findings with evidence and recommendation, and completeness of collection for this limited scope. 0 = no findings; 1 = findings; 2 = incomplete/error. Completeness does not mean compliance. Output is a new file only.

## Scope limitations

- One project at a time. Shared VPC host and service projects, other peered projects, and external networks are not automatically discovered or audited.
- Classic VPC firewall rules only; not effective hierarchical/global/regional network firewall policies, priority evaluation, target selectors, implied rules, address-group evaluation, split CIDRs that collectively cover the internet, or reachability. No assertion that a particular VM is exposed.
- Route list is not an effective per-VM route table and does not represent all dynamic routes; no active BGP or NAT status queries.
- Compute-managed flow log flag does not reflect Network Management API configurations at subnet/VPC/organization scope. Some special-purpose subnets may not support logging; verify applicability.
- Pairwise overlap checks are quadratic, appropriate for small project inventory; not a large fleet optimizer. IPv6 external/internal prefix fields and primary/secondary IPv4 only.
- No packet probes, remediation, compliance certification, organization-wide IAM analysis or public load balancer inventory.

## IAM

iam/example-custom-role.yaml lists the six required Compute list permissions. This is a review template, not a deployment command. A project administrator must validate the permissions, create and bind an approved role to the correct identity and project if needed, and account for quota-project or organization policies separately. No role was created or bound.

## References

- [Compute API networks.list](https://cloud.google.com/compute/docs/reference/rest/v1/networks/list)
- [subnetworks.aggregatedList](https://cloud.google.com/compute/docs/reference/rest/v1/subnetworks/aggregatedList)
- [firewalls.list](https://cloud.google.com/compute/docs/reference/rest/v1/firewalls/list)
- [routes.list](https://cloud.google.com/compute/docs/reference/rest/v1/routes/list)
- [instances.aggregatedList](https://cloud.google.com/compute/docs/reference/rest/v1/instances/aggregatedList)
- [routers.aggregatedList](https://cloud.google.com/compute/docs/reference/rest/v1/routers/aggregatedList)
- [VPC firewall rule semantics](https://cloud.google.com/firewall/docs/firewalls)
- [Flow logging configuration](https://cloud.google.com/vpc/docs/using-flow-logs)
- [Compute IAM](https://cloud.google.com/compute/docs/access/iam)

Validation: offline unit tests and synthetic demo verified locally; no authenticated live API run, deployed resources or repository publication.
