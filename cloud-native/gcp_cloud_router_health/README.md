# GCP Cloud Router Health Monitor

Read runtime BGP peer status for one router and check expected peer count. Requires compute.routers.get and applicable getRouterStatus permission. Live: --project --region --name --expected-peers. BGP up is not proof of VPN health or traffic.

From cloud-native run mock demo: `python -m gcp_cloud_router_health --fixture gcp_cloud_router_health/mock.json`. The live mode omits fixture and requires explicit approved scope. Run `python -B -m unittest -v`. Exit 1 indicates unfavorable/unknown evidence; 2 indicates invalid/API error.
