# Multi-Cloud IPAM and CIDR Overlap Validator

Collect Azure VNet ranges and Google primary/secondary subnetwork CIDRs; optionally add reviewed on-prem JSON list of name/cidr records using --onprem-file. Detect cross-domain overlaps using sorted IP intervals, separate IPv4/IPv6, bounded inventory. Does not flag intentional same-domain nesting. Live --subscription --project; list permissions required. Review exceptions and NAT with owners.

From cloud-native run mock: `python -m multicloud_ipam_validator --fixture multicloud_ipam_validator/mock.json`. Then `python -B -m unittest -v`. Omit fixture only to run explicitly approved live diagnostic. Exit 1 indicates unfavorable/unknown evidence, 2 invalid/API error.
