# Azure Network Watcher Next Hop

Query next hop for a VM source/destination IPv4 pair. Requires enabled Network Watcher in region, approved VM/NIC and diagnostic action permission. Live: --subscription --resource-group --name (VM) --source --destination; optional --nic. Next hop alone is not connectivity.

From cloud-native run mock demo: `python -m azure_network_watcher_next_hop --fixture azure_network_watcher_next_hop/mock.json --source 10.60.10.4 --destination 10.90.10.7`. The live mode omits fixture and requires explicit approved scope. Run `python -B -m unittest -v`. Exit 1 indicates unfavorable/unknown evidence; 2 indicates invalid/API error.
