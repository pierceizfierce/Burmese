# Azure NSG Security Analyzer

Reads NIC effective NSGs; flags broad inbound management allows (TCP 22/3389 or wildcard/range) from Internet/any-source patterns. Heuristic only, not priority calculation, reachability or complete risk audit. Requires Microsoft.Network/networkInterfaces/effectiveNetworkSecurityGroups/action on approved NIC. Example: `python -m azure_nsg_security --fixture azure_nsg_security/mock.json`. Live: explicit --subscription --resource-group --name.

From cloud-native: `python -B -m unittest -v`. Exit 0 favorable evidence, 1 unfavorable/unknown, 2 input/API error. Synthetic fixtures require no CLI.
