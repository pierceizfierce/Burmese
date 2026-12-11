# GCP Cloud VPN Tunnel Monitor

Read specific named, regional Cloud VPN tunnels via gcloud compute vpn-tunnels describe; compare expected count and ESTABLISHED status, never emit raw details or shared secret fields. Live: --project --region --name mock-tunnel0 --name mock-tunnel1 (replace with approved names); requires compute.vpnTunnels.get. No BGP or traffic proof.

From cloud-native run mock: `python -m gcp_vpn_tunnel_monitor --fixture gcp_vpn_tunnel_monitor/mock.json`. Then `python -B -m unittest -v`. Omit fixture only to run explicitly approved live diagnostic. Exit 1 indicates unfavorable/unknown evidence, 2 invalid/API error.
