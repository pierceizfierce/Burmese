# Interview guide

## 60-second pitch

I built a read-only GCP Cloud Network Auditor in Python. It collects VPCs, subnets, classic firewall rules, routes, VM network interfaces and Cloud Router NAT configurations through the Compute Engine API. It identifies repeatable security review candidates such as any-source SSH/RDP, potential subnet overlap before interconnection, external IPs and missing Compute-managed flow log flags. It separates collection from evaluation so the same logic runs offline with mock data and unit tests.

## Walk through the code

1. RESOURCES identifies which resources are global versus aggregated across regions/zones.
2. collect_resource builds a fixed HTTPS endpoint, sends GET, reads page tokens and handles partial scope warnings.
3. collect_live obtains ADC and records missing data rather than assuming the environment is clean.
4. audit projects only necessary fields and applies deterministic checks.
5. covers_port handles exact ports, ranges, omitted ports, numeric TCP and all protocols.
6. Python ipaddress calculates address overlap reliably rather than comparing strings.
7. JSON provides consistent output for CI or a future dashboard, and exit codes indicate findings or incomplete evidence.

## Interview questions

**Why not just use the cloud dashboard?**
The console exposes inventory. This script applies reproducible rules across objects, produces evidence and potential remediation steps, and can run offline against approved exports. It does not replace native effective-policy analysis or Security Command Center.

**What makes public SSH risky?**
A classic ingress ALLOW with 0.0.0.0/0 or ::/0 and TCP/22 can match any source. Effective access still depends on policy precedence, target membership, routes, external or internal connectivity, and listeners. Investigate those before changing the rule.

**Why include IPv6?**
IPv6 any-source ::/0 can pose the same management exposure risk as IPv4. IPv6 addresses and subnet prefixes need explicit consideration.

**How would overlapping networks cause trouble?**
Two isolated VPCs may legitimately reuse address space. Overlap becomes a design concern when connecting them or integrating routes; use address planning or approved translation where appropriate.

**Does an external IP mean a VM is reachable?**
No. It means an external address is configured. Check effective firewalls, routing and workload listeners separately.

**Does a false flow log flag mean there are no logs?**
No. Network Management API configurations can enable logging at other scopes without changing the Compute subnet flag.

**What does Cloud NAT do?**
Public Cloud NAT can provide outbound internet connectivity for supported resources without external IPv4 addresses; it does not provide unsolicited inbound access. The project inventories configuration, not translation or runtime success.

**Why use ADC and a custom role?**
Credential handling stays with Google authentication libraries; IAM grants only required list permissions. No service account keys in the source.

**What happens on 403 or partial API results?**
Collection records UNKNOWN and the report exits 2. This prevents interpreting missing data as compliance.

**What would you add next?**
Effective network firewall evaluation, Shared VPC host/service project correlation, Network Management flow-log inventory, read-only Cloud Router runtime state and approved lab integration tests.

## Demo talking points

Run python audit.py --demo. Explain the permissive SSH and RDP rule findings, the primary/secondary prefix overlap, and why the external-IP and logging findings are recommendations rather than proof of exposure. Then show the JSON and tests. No live GCP validation was performed.
