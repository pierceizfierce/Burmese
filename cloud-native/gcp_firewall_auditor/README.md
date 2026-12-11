# GCP Firewall Security Auditor

Inspect VPC firewall rules for broad ingress management permits such as public TCP 22/3389 or all protocols. Filter exact VPC; disabled rules excluded. No effective-policy verdict, target evaluation, hierarchy/global policy analysis or reachability proof. Live --project --network; requires compute.firewalls.list.

From cloud-native run mock: `python -m gcp_firewall_auditor --fixture gcp_firewall_auditor/mock.json --project atlas-example-lab --network atlas-vpc`. Then `python -B -m unittest -v`. Omit fixture only to run explicitly approved live diagnostic. Exit 1 indicates unfavorable/unknown evidence, 2 invalid/API error.
