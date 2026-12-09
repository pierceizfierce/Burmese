# Security

Use only approved projects and identities. Live collection uses Application Default Credentials and the read-only Compute OAuth scope. The application does not accept credentials as CLI arguments, embed keys, or invoke write APIs. HTTP calls are HTTPS to a fixed endpoint, without redirects. Credential refresh may contact Google or a configured identity provider. Only use trusted ADC configuration and trusted dependency sources.

The custom IAM role example is limited to list permissions; avoid Owner, Editor or administrator grants. IAM changes require administrator review and approval. Listing instances can return sensitive metadata; the script projects only selected networking fields and never persists raw API responses. Reports contain IP addresses, VPC names and configuration details; keep them in restricted directories and redact before sharing. Avoid committing any real inventory or credentials. Gitignore is not a security boundary.

The tool detects candidates for examination, not confirmed vulnerabilities. Validate effective firewall policies, target scope, business requirements, Shared VPC ownership and routing before recommending changes. Logging may incur cost; do not enable it indiscriminately. No automatic remediation exists.

Dependencies are version bounded, not fully locked; assess current patches and transitive packages before production use. Report security issues privately to the maintainer with sanitized evidence.
