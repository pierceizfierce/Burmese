# Security

Mock mode is fully offline. The optional Linux collector reads explicitly selected local interfaces and does not require privileged commands. For device counters, use an approved external read-only collector with SNMPv3 authPriv or secure vendor APIs, scoped to authorized devices; never embed community strings, passwords or keys. Do not clear counters or change interface state to collect data.

Telemetry can reveal device addresses, names, traffic patterns and boot identifiers. Keep files in restricted directories and redact prior to sharing. Reports are created exclusively; no overwrite. Use trusted collector paths, atomic updates, reasonable sampling intervals and retention. Large histories consume memory; bound file sizes before production use.

No remediation, live alert notifications or automatic infrastructure changes. Confirm faults with interface details, hardware counters, logs and traffic patterns before escalating.
