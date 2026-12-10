# Security — Kubernetes Deployment Image Rollback Manager

Explicit trusted kubeconfig, context and namespace; verified TLS, bounded requests, no real secrets or cluster outputs committed. Review example RBAC and bind only approved identity. Unit tests use mock API transport.

Mutation requires explicit context/revision confirmation; prior image provenance must be reviewed. No force-conflict, automatic retries or deletion.
