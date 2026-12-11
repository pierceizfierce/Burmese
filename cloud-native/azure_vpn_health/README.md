# Azure VPN Gateway Health Monitor

Reads BGP peer status for explicit gateway. Compares connected peer count with expected count; evidence does not establish IPsec tunnel health or traffic. Requires scoped Microsoft.Network/virtualNetworkGateways/getBgpPeerStatus/action. Example: `python -m azure_vpn_health --fixture azure_vpn_health/mock.json --expected-peers 2`. Live: explicit --subscription --resource-group --name.

From cloud-native: `python -B -m unittest -v`. Exit 0 favorable evidence, 1 unfavorable/unknown, 2 input/API error. Synthetic fixtures require no CLI.
