# Interview guide

## Pitch

I built an offline hybrid route diagnostics tool for Azure, Google Cloud and an on-premises branch. It follows normalized active routes in both directions, detects missing paths and loops, validates expected stateful firewall traversal, compares BGP advertisements against an allowlist and reports route drift. It uses realistic fictional topology variables and no cloud credentials.

## Explain the demo

The original route on Azure's gateway sends traffic to the spoke through the firewall. The changed snapshot sends it directly to the spoke. Forward and return routes can both reach their destination subnets, yet a stateful firewall is omitted in one direction. The same change affects the branch flow. An unexpected default BGP advertisement is also observed, but the tool does not claim it was installed or caused the bypass.

## Questions

**Why analyze both directions?** Stateful devices need the appropriate return traffic and session context. Asymmetric paths can be intentional, so the analyzer checks declared required traversal rather than treating every asymmetry as a failure.

**How does longest prefix match work?** The most specific matching active route is selected. This tool assumes provider-specific precedence has already been resolved in the snapshot; it does not simulate every Azure/GCP routing exception.

**Why BGP over IPsec?** IPsec protects transport between domains; BGP exchanges prefixes dynamically. HA requires multiple validated tunnels and sessions. Google Cloud Router manages route exchange while the VPC data plane forwards packets.

**Why compare against a baseline?** To see precisely which route was added or removed, even when both directions still have a valid route.

**What is a route leak?** Unexpected advertisement outside the agreed routing policy. A default route may be legitimate under a different policy; the finding is specific to the mock allowlist.

**Why offline?** No cloud costs, credentials or accidental production changes. The same logic can consume sanitized effective route snapshots. Production integration would require approved read-only access and provider-specific normalization.

**What is not verified?** Actual connectivity, effective NSG/firewall rules, NAT, encryption negotiation, provider HA compatibility and BGP best-path selection. Tests validate the model, not a deployed cloud network.

## Study order

Read examples/build_mock.py first to understand the topology variables, then select_route(), trace(), analyze(), and tests/test_analyze.py. Run the baseline and current snapshot separately; explain the changed next hop and why simply finding a route is insufficient.
