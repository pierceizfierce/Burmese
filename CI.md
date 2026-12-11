# GitHub Actions â€” Python CI

The root [workflow](.github/workflows/cloud-network-ci.yml) checks the
60 offline cloud-network labs. It runs on:

- Pull requests targeting `master`
- Pushes to `master`
- Manual runs from the Actions tab (after the workflow is on the default branch)

## Local verification

Run from the repository root with the appropriate tools installed.
For Ansible, use a supported Linux controller such as Ubuntu WSL;
for Terraform, install Terraform 1.14.3 or supply its path with
`--terraform`.

```sh
python -B cloud-network-labs/run_tests.py
```

## Security and scope

The workflow grants only read access to repository contents, does not
persist checkout credentials, pins action dependencies to full commit
SHAs, and does not request cloud secrets or identity tokens.
Tests use synthetic fixtures and do not provision infrastructure.
The workflow intentionally excludes legacy and live-provider projects,
which require their own reviewed testing strategy.

## Review results

Open GitHub's Actions tab, select the workflow and run, then open
the Validate cloud network labs job. A failed assertion or unexpected
exit makes the job fail. Healthy, unhealthy and missing-input cases
(where supported) exercise expected outcomes; expected diagnostic
rejections count as successful negative tests.

Once a successful pull request check exists, configure branch protection
to require it if desired. Do not bypass required checks.

## Native automation CI

The [native Kubernetes workflow](.github/workflows/native-kubernetes-ci.yml)
validates the new [native automation projects](./kubernetes-native). It is separate from
the existing evidence-lab workflow and requires no cloud credentials or live
deployments. Native provider tests use mocked plans only.

Batch 2 extends native validation to the new cloud and Kubernetes projects. The workflows remain test-only; the VPN and other Terraform tests use mocked providers and no real credentials.

Batch 3 adds DNS/NetworkPolicy/Ingress diagnostics, guarded Ansible rollout and host tests, and five native Terraform roots. GitHub Actions remains limited to mocked plans, offline render and unit tests.

Batch 4 extends offline tests to cloud-native Python tools, new Kubernetes diagnostics, two Terraform roots and Ansible guardrail checks. No live deployments.

Batch 5 extends the cloud diagnostics suite, one native mock Terraform root, and offline Ansible VM, hardening and certificate guardrail tests. No live deployment or probing in CI.

Batch 6 extends the cloud diagnostics suite, one native mock Terraform root, and offline Ansible GCP VM, patch and hybrid topology backup tests. No live deployment or probing in CI.
