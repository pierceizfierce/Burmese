# Azure ExpressRoute Diagnostics

Read circuit and private peering provisioning from az network express-route show. Does not verify BGP runtime, redundant paths or provider circuit health. Live: --subscription --resource-group --name (circuit).

From cloud-native run mock demo: `python -m azure_expressroute_diagnostics --fixture azure_expressroute_diagnostics/mock.json`. The live mode omits fixture and requires explicit approved scope. Run `python -B -m unittest -v`. Exit 1 indicates unfavorable/unknown evidence; 2 indicates invalid/API error.
