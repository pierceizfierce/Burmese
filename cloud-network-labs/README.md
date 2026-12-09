# Cloud Network Engineering Labs

60 standalone offline labs grouped by engineering domain. Each project consumes synthetic or normalized evidence, not live cloud resources. Existing projects remain separate.

| Category | Project | Purpose |
|---|---|---|
| routing | [bgp-neighbor-health](./routing/bgp-neighbor-health) | Validate routing adjacency readiness |
| routing | [bgp-prefix-limit](./routing/bgp-prefix-limit) | Detect excessive route advertisements |
| routing | [route-leak-prevention](./routing/route-leak-prevention) | Detect unexpected route redistribution |
| routing | [default-route-control](./routing/default-route-control) | Verify intended default route ownership |
| routing | [asymmetric-path-review](./routing/asymmetric-path-review) | Check bidirectional path symmetry indicators |
| routing | [ecmp-path-readiness](./routing/ecmp-path-readiness) | Validate redundant equal-cost paths |
| routing | [route-convergence](./routing/route-convergence) | Evaluate routing change recovery |
| routing | [cidr-overlap-review](./routing/cidr-overlap-review) | Validate precomputed IPAM intersection findings |
| routing | [nat-capacity](./routing/nat-capacity) | Review translation resource headroom |
| routing | [mtu-path-assessment](./routing/mtu-path-assessment) | Compare path MTU evidence against policy |
| security | [management-access](./security/management-access) | Review management-plane exposure |
| security | [firewall-rule-shadowing](./security/firewall-rule-shadowing) | Review precomputed rule shadowing findings |
| security | [firewall-change-gate](./security/firewall-change-gate) | Require review evidence before policy change |
| security | [certificate-expiry](./security/certificate-expiry) | Assess certificate lifecycle evidence |
| security | [tls-posture](./security/tls-posture) | Review TLS configuration observations |
| security | [segmentation-audit](./security/segmentation-audit) | Validate workload boundary evidence |
| security | [security-log-delivery](./security/security-log-delivery) | Check delivery and observability readiness |
| security | [aaa-readiness](./security/aaa-readiness) | Review authentication and emergency access |
| security | [vpn-crypto-review](./security/vpn-crypto-review) | Audit negotiated tunnel security evidence |
| security | [egress-control](./security/egress-control) | Review outbound security exceptions |
| operations | [interface-error-budget](./operations/interface-error-budget) | Assess physical interface error deltas |
| operations | [link-utilization](./operations/link-utilization) | Evaluate interface utilization headroom |
| operations | [redundant-uplink-health](./operations/redundant-uplink-health) | Review uplink resiliency |
| operations | [vlan-trunk-readiness](./operations/vlan-trunk-readiness) | Review VLAN consistency evidence |
| operations | [dns-latency](./operations/dns-latency) | Review name resolution observations |
| operations | [ntp-health](./operations/ntp-health) | Evaluate clock synchronization |
| operations | [dhcp-capacity](./operations/dhcp-capacity) | Assess address pool exhaustion |
| operations | [packet-loss-budget](./operations/packet-loss-budget) | Evaluate measured network quality |
| operations | [backup-recovery-readiness](./operations/backup-recovery-readiness) | Verify recovery evidence |
| operations | [maintenance-preflight](./operations/maintenance-preflight) | Check documented change prerequisites |
| hybrid | [vpn-tunnel-failover](./hybrid/vpn-tunnel-failover) | Assess dual tunnel resilience |
| hybrid | [private-link-readiness](./hybrid/private-link-readiness) | Review private connectivity evidence |
| hybrid | [wan-path-sla](./hybrid/wan-path-sla) | Evaluate inter-site path health |
| hybrid | [cross-cloud-route-consistency](./hybrid/cross-cloud-route-consistency) | Review equivalent route exchange evidence |
| hybrid | [hybrid-dns-forwarding](./hybrid/hybrid-dns-forwarding) | Review split horizon and forwarding evidence |
| hybrid | [transit-hub-resilience](./hybrid/transit-hub-resilience) | Check hub failure domain readiness |
| hybrid | [interconnect-capacity](./hybrid/interconnect-capacity) | Review private circuit utilization |
| hybrid | [cross-cloud-egress-budget](./hybrid/cross-cloud-egress-budget) | Assess egress volume and route intent |
| aws | [aws-vpc-flow-log-review](./aws/aws-vpc-flow-log-review) | Validate VPC flow log coverage evidence |
| aws | [aws-transit-route-review](./aws/aws-transit-route-review) | Assess transit attachment route intent |
| aws | [aws-direct-connect-review](./aws/aws-direct-connect-review) | Review private circuit resiliency evidence |
| aws | [aws-security-group-exposure](./aws/aws-security-group-exposure) | Review normalized security group exposure |
| aws | [aws-route53-resolver-review](./aws/aws-route53-resolver-review) | Assess resolver endpoint redundancy and forwarding |
| aws | [aws-network-acl-review](./aws/aws-network-acl-review) | Review stateless ACL path evidence |
| aws | [aws-nat-gateway-health](./aws/aws-nat-gateway-health) | Assess normalized NAT gateway observations |
| aws | [aws-private-endpoint-review](./aws/aws-private-endpoint-review) | Assess VPC endpoint policy and private DNS evidence |
| aws | [aws-load-balancer-target-review](./aws/aws-load-balancer-target-review) | Assess target group resilience |
| azure | [azure-nsg-flow-review](./azure/azure-nsg-flow-review) | Review normalized NSG policy exposure |
| azure | [azure-vnet-peering-review](./azure/azure-vnet-peering-review) | Evaluate VNet peering state and address evidence |
| azure | [azure-expressroute-review](./azure/azure-expressroute-review) | Assess private connectivity failover evidence |
| azure | [azure-firewall-route-review](./azure/azure-firewall-route-review) | Review inspection-path evidence |
| azure | [azure-private-dns-review](./azure/azure-private-dns-review) | Assess private zone resolution evidence |
| azure | [azure-vpn-gateway-review](./azure/azure-vpn-gateway-review) | Assess gateway tunnel health and failover |
| azure | [azure-udr-next-hop-review](./azure/azure-udr-next-hop-review) | Review effective route next-hop intent |
| azure | [azure-load-balancer-probe-review](./azure/azure-load-balancer-probe-review) | Assess backend probe readiness |
| azure | [azure-network-watcher-evidence](./azure/azure-network-watcher-evidence) | Review exported path diagnostic evidence |
| gcp | [gcp-vpc-firewall-review](./gcp/gcp-vpc-firewall-review) | Review normalized firewall exposure |
| gcp | [gcp-cloud-router-review](./gcp/gcp-cloud-router-review) | Assess exported cloud router adjacency evidence |
| gcp | [gcp-cloud-nat-review](./gcp/gcp-cloud-nat-review) | Assess exported NAT capacity evidence |
| gcp | [gcp-cloud-dns-review](./gcp/gcp-cloud-dns-review) | Assess private DNS readiness evidence |

## Find a lab quickly

- **aws**: 9 projects
- **azure**: 9 projects
- **gcp**: 4 projects
- **hybrid**: 8 projects
- **operations**: 10 projects
- **routing**: 10 projects
- **security**: 10 projects

The platform-specific records are normalized training fixtures, not official metric schemas. Acceptance thresholds are adjustable lab assumptions, not vendor mandates. Keep operational evidence outside the repository.
