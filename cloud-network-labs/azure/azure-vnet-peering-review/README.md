# Azure Vnet Peering Review

Evaluate VNet peering state and address evidence.

Category: azure. **Offline evidence/intent lab, not a live collector or deployment.**

## Architecture

A normalized, synthetic evidence record is checked against locally documented criteria. An operator supplies observations from authorized tools or exports; this module does not obtain cloud metrics, establish connections, or infer actual reachability.

## Illustrative lab topology

Use documentation-only addresses to reason about the path: client `192.0.2.10`,
transit gateway `198.51.100.1`, and destination `203.0.113.20`. In a
hybrid lab, map the client to an on-premises site, transit to the cloud
edge, and destination to an AWS or Azure workload. GCP exercises can
use the same topology with a GCP workload. These addresses are not
probed by the validator.

## Example acceptance criteria

| Field | Comparison | Lab threshold |
|---|---|---|
| `connected_peerings` | `>=` | `2` |
| `overlapping_networks` | `==` | `0` |
| `gateway_transit_reviewed` | `==` | `true` |

These thresholds are illustrative, not universal vendor requirements. Numeric inputs must be finite and nonnegative; boolean inputs must be actual booleans.

## Quick start

```text
python diagnose.py healthy.json
```

Healthy synthetic input passes. Negative input: `python diagnose.py unhealthy.json (exit 1)`. Missing evidence fails closed.

## Operational walkthrough

1. Define the service scope, source, timestamp and approved thresholds.
2. Collect authorized read-only evidence, normalize the named fields and remove secrets.
3. Run the validator locally; investigate failures and verify using independent evidence.
4. Document findings and review any remediation separately. No automatic changes occur.

## Security and limitations

No credentials, cloud SDK, device login or live network calls are needed. Do not commit real evidence or state. A passing check only indicates the supplied observations met these lab criteria; it is not proof of production health.

## Interview talking points

Explain why these three indicators matter, how stale or incomplete evidence can mislead, how you would map source-specific telemetry into the schema, and how you would validate recovery before closing an incident.
