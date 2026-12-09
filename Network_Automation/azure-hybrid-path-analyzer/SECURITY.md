# Security

This offline analysis tool uses no credentials, secrets, network connections, cloud APIs or write operations against infrastructure. Mock values are intentionally fictional; never commit production route tables, public peer addresses, firewall topology or VPN secrets. Treat real snapshots and reports as sensitive.

The policy model requires cross-domain adjacency encryption and explicitly declared firewall traversal in both directions. Flags reflect supplied configuration evidence only; verify actual IKE/IPsec algorithms, authentication, tunnel state, network security policies and routing with authorized tools before changes. Use approved strong cryptography and protected secret storage; do not disable verification or firewall rules.

Store reports in a protected directory. Reports never overwrite existing files. The mock generator overwrites only its two synthetic fixture files. No automatic remediation exists. Any live integration would require separate design, read-only roles and explicit authorization.

Report defects privately to the maintainer using sanitized fixtures.
