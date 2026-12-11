# Azure Private DNS Troubleshooter

Correlate exact VNet link and named private DNS A record; requires zone/link and record read permission. Live: --subscription --resource-group --name (zone) --record (relative A record) --vnet-id (full ARM ID). Does not query resolver or prove DNS path.

From cloud-native run mock demo: `python -m azure_private_dns_troubleshooter --fixture azure_private_dns_troubleshooter/mock.json --record web --vnet-id /subscriptions/11111111-2222-4333-8444-555555555555/resourceGroups/atlas-rg/providers/Microsoft.Network/virtualNetworks/spoke`. The live mode omits fixture and requires explicit approved scope. Run `python -B -m unittest -v`. Exit 1 indicates unfavorable/unknown evidence; 2 indicates invalid/API error.
