# Azure VNet Peering Auditor

Directional peering state, provisioning and gateway/forwarded traffic review; not reverse-path analysis. Live: --subscription --resource-group --name (VNet).

From cloud-native run mock demo: `python -m azure_vnet_peering_auditor --fixture azure_vnet_peering_auditor/mock.json`. The live mode omits fixture and requires explicit approved scope. Run `python -B -m unittest -v`. Exit 1 indicates unfavorable/unknown evidence; 2 indicates invalid/API error.
