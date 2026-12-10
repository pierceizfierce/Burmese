# GitHub Actions — Python CI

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
