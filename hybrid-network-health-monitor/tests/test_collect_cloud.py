import json
from pathlib import Path
from unittest.mock import Mock
import unittest
import collect_cloud as c


class CollectorTests(unittest.TestCase):
    def test_azure_exact_tunnel_and_peer(self):
        session=Mock()
        a=Mock(status_code=200)
        a.json.return_value={"properties":{"tunnelConnectionStatus":[{"tunnel":"wrong","connectionStatus":"Connected"},{"tunnel":"atlas-a","connectionStatus":"NotConnected"}]}}
        b=Mock(status_code=200)
        b.json.return_value={"value":[{"neighbor":"169.254.21.2","localAddress":"169.254.21.1","state":"Connected"}]}
        session.request.side_effect=[a,b]
        d=dict(subscription="11111111-2222-4333-8444-555555555555",resource_group="atlas-rg",connection="atlas-conn",tunnel="atlas-a",gateway="atlas-gw",local_ip="169.254.21.1",peer_ip="169.254.21.2")
        self.assertEqual(c.azure_endpoint(session,{},d)["vpn"],"down")
        self.assertEqual(session.request.call_args.args[0],"POST")
        self.assertFalse(session.request.call_args.kwargs["allow_redirects"])

    def test_gcp_exact_peer(self):
        session=Mock()
        a=Mock(status_code=200);a.json.return_value={"status":"ESTABLISHED"}
        b=Mock(status_code=200);b.json.return_value={"result":{"bgpPeerStatus":[{"name":"peer-a","peerIpAddress":"169.254.21.1","ipAddress":"169.254.21.2","linkedVpnTunnel":"https://compute.googleapis.com/compute/v1/projects/atlas-demo/regions/us-central1/vpnTunnels/atlas-a","status":"UP"}]}}
        session.request.side_effect=[a,b]
        d=dict(project="atlas-demo",region="us-central1",tunnel="atlas-a",router="atlas-router",peer_name="peer-a",peer_ip="169.254.21.1",local_ip="169.254.21.2")
        self.assertEqual(c.gcp_endpoint(session,d)["bgp"],"established")

    def test_http_pending_unknown(self):
        s=Mock();s.request.return_value.status_code=202
        self.assertEqual(c.call(s,"POST","https://management.azure.com",{}),{})

    def test_bad_identifier(self):
        with self.assertRaises(ValueError): c.part("../secret")

    def test_external_probe_not_refreshed(self):
        config={"paths":[{"id":"p","endpoints":["azure","branch"]}],"cloud_endpoints":{"azure":{"provider":"azure"}},"external_endpoints":["branch"]}
        old={"paths":[{"id":"p","endpoints":{"branch":{"timestamp":"old"}},"probe":{"timestamp":"old"}}]}
        result=c.collect(config,old,lambda d:{"timestamp":"new","vpn":"up","bgp":"established"},Mock())
        self.assertEqual(result["paths"][0]["probe"]["timestamp"],"old")
        self.assertEqual(result["paths"][0]["endpoints"]["branch"]["timestamp"],"old")

