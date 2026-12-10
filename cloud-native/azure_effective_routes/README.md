# Azure Effective Route Analyzer

Reads effective routes from a named NIC and selects all active longest-prefix candidates for destination IP. Does not decide equal-prefix precedence or actual reachability. NIC must be attached to a running VM. Required scoped action Microsoft.Network/networkInterfaces/effectiveRouteTable/action; consult official role definitions. Example: `python -m azure_effective_routes --fixture azure_effective_routes/mock.json --destination 10.90.10.7`. Live: replace fixture with --subscription, --resource-group, --name (NIC).

From cloud-native: `python -B -m unittest -v`. Exit 0 favorable evidence, 1 unfavorable/unknown, 2 input/API error. Synthetic fixtures require no CLI.
