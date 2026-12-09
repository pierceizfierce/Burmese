# Azure Hybrid Path Analyzer

An offline Python diagnostic project for Azure-to-GCP and Azure-to-on-premises networking. It models active forwarding routes, checks both directions of a flow, compares expected BGP advertisements and detects route changes.

## Mock architecture

```text
                 Azure spoke: 10.20.1.0/24
                           |
                    Azure Firewall
                           |
                   Azure VPN gateway (ASN 65515)
                      /                 \
           IPsec/BGP /                   \ IPsec/BGP
                    /                     \
     GCP HA VPN / Cloud Router        Branch router
     ASN 64514                        ASN 64520
     VPC 10.30.1.0/24                 LAN 10.10.1.0/24
```

The fixture additionally models a possible gateway-to-spoke bypass adjacency. GCP VPC is a logical forwarding node; Cloud Router manages BGP, not packet forwarding. This is a simplified logical topology, not a deployable gateway implementation or service-level availability design. Production HA requires validated tunnel redundancy, compatible IKE/IPsec proposals, BGP interfaces, gateway configuration, effective route propagation and firewall policies.

All addresses, resource names, ASNs and routes are populated fictional values. Public peer IPs are RFC 5737 documentation addresses. No credentials or real infrastructure identifiers are included.

## Run locally

Python 3.11+; standard library only. No cloud accounts, SDKs or deployment.

```shell
python analyze.py --demo
python analyze.py --demo --format json --output report.json
python analyze.py --input examples/baseline.json
python analyze.py --input examples/current.json --baseline examples/baseline.json
python -m unittest discover -s tests -v
```

The baseline is clean under the declared checks. The demo intentionally flags two firewall traversal failures, a default advertisement outside the allowlist, and a route removal/addition. Exit status: 0 no findings, 1 modeled faults/warnings, 2 incomplete evidence or bad input/output. A PASS means a modeled destination subnet was reached, not that actual traffic passed.

## Walkthrough

1. examples/build_mock.py contains variables for Azure/GCP/branch CIDRs, VM IPs and ASNs. Run it to regenerate only the synthetic JSON fixtures.
2. select_route() finds the longest matching active prefix. Equal longest prefixes with different next hops are UNKNOWN rather than guessed.
3. trace() follows logical adjacencies in the snapshot; reports missing routes, explicit discard, loops, unknown hops, down links and cross-domain links without declared encryption.
4. analyze() checks CIDR overlaps, BGP session state, unexpected/missing advertised prefixes and required firewall traversal in both directions.
5. Route drift compares active route tuples between baseline and current snapshots.

## Snapshot format

See examples/baseline.json for a complete populated input. nodes maps forwarding node names to domain, owned prefixes and routes (prefix, next, origin, active). next is a node name, local or drop. links are bidirectional logical edges with a and b node names, state and encrypted flag. bgp entries describe observed session state and exact allowlist/received prefixes. flows specify source/destination IP, attachment nodes, port, protocol and required traversal firewalls. Flow ports are context only, not ACL evaluation.

Input routes must represent normalized active forwarding decisions, not raw candidate RIBs. Azure UDR, BGP and system precedence and GCP route-selection exceptions are not reimplemented. If equal active routes exist, the tool reports ambiguity on different next hops. The model does not calculate BGP best path or tie breaking. BGP received routes and forwarding routes are independent evidence: an unexpected advertisement need not have been installed. No inferred transit between GCP and branch.

## Security and limitations

The tool is offline by design and never contacts cloud APIs or sends packets. The encrypted flag is supplied snapshot evidence, not proof of tunnel cryptography. It checks required logical traversal, not NSG/firewall allow/deny rules, NAT, actual TLS, IKE negotiation, active sessions, real traffic symmetry or failover. Asymmetry alone is not always a fault; a required stateful firewall bypass is a policy finding. Validate using approved effective-route exports, gateway BGP status, firewall logs and packet captures before production remediation.

## Official references

- [Azure virtual network routing](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-udr-overview)
- [Azure VM routing diagnostics](https://learn.microsoft.com/en-us/troubleshoot/azure/virtual-network/diagnose-network-routing-problem)
- [Azure-to-GCP HA VPN tutorial](https://cloud.google.com/network-connectivity/docs/vpn/tutorials/create-ha-vpn-connections-google-cloud-azure)
- [Google Cloud Router overview](https://cloud.google.com/network-connectivity/docs/router/concepts/overview)

Local synthetic demo and unit tests verified. No clouds connected, deployed or published.
