# Network Root Cause Analysis Toolkit
Offline incident evidence correlation and triage. Mock branch 10.10.0.0/16, Azure 10.20.0.0/16, BGP peer 192.0.2.2. Run python analyze.py --demo or --input approved-evidence.json --output report.json. Python 3.11+, no dependencies or live systems.
## Design
Filter events by explicit path and UTC incident window, validate unique IDs, order chronology, score supported hypotheses using distinct signal types. Physical/underlay, routing/VPN, firewall policy, DNS and application candidates carry supporting and counter-observation IDs and next checks. Generic symptoms alone don't identify a cause. Counter-observations may be recovery, not contradictions; review timing and collection provenance. Scores are not statistical probabilities. All hypotheses UNCONFIRMED. 1 indicates review needed; 2 insufficient/error.
## Evidence workflow
Normalize trusted exports from interface monitor, gateway telemetry, firewall logs and workload probes into the fixture schema. Only allowlisted path IDs and timestamp window contribute. No commands or remediation. Require independent evidence, reproduce/canary as authorized, verify recovery and document actual causal chain before declaring RCA. Tests exercise scope, deduplication, chronology and absent data; not a production incident.

Policy changes occurring after the first observed probe failure do not contribute to the security-policy hypothesis score; they remain in the timeline.
