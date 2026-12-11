# Multi-Cloud Network Inventory Collector

Read Azure VNet list and GCP subnets, report counts of VNet/subnet/VPCs observed and IP ranges. No credentials or raw identities, bounded and explicit subscription/project. Not full topology, GCP networks with no subnets omitted. Live --subscription --project; approved list permissions required.

From cloud-native run mock: `python -m multicloud_network_inventory --fixture multicloud_network_inventory/mock.json`. Then `python -B -m unittest -v`. Omit fixture only to run explicitly approved live diagnostic. Exit 1 indicates unfavorable/unknown evidence, 2 invalid/API error.
