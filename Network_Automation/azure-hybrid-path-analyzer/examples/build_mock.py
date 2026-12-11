"""Generate fictional route snapshots; all values are populated lab variables."""

import copy
import json
from pathlib import Path

AZURE_CIDR = "10.20.1.0/24"
GCP_CIDR = "10.30.1.0/24"
ONPREM_CIDR = "10.10.1.0/24"
AZURE_ASN, GCP_ASN, ONPREM_ASN = 65515, 64514, 64520
AZURE_VM, GCP_VM, ONPREM_VM = "10.20.1.10", "10.30.1.10", "10.10.1.25"


def route(prefix, next_hop, origin):
    return dict(prefix=prefix, next=next_hop, origin=origin, active=True)


def node(domain, routes, owned=()):
    return dict(domain=domain, routes=routes, owned=list(owned))


def link(a, b, encrypted=False):
    return dict(a=a, b=b, state="up", encrypted=encrypted)


def build():
    # Logical edges represent approved forwarding adjacency, not deployable cloud resources.
    nodes = {
        "azure-spoke": node(
            "azure",
            [
                route(AZURE_CIDR, "local", "system"),
                route(GCP_CIDR, "azure-firewall", "UDR"),
                route(ONPREM_CIDR, "azure-firewall", "UDR"),
            ],
            [AZURE_CIDR],
        ),
        "azure-firewall": node(
            "azure",
            [
                route(AZURE_CIDR, "azure-spoke", "effective"),
                route(GCP_CIDR, "azure-vpn", "effective"),
                route(ONPREM_CIDR, "azure-vpn", "effective"),
            ],
        ),
        "azure-vpn": node(
            "azure",
            [
                route(AZURE_CIDR, "azure-firewall", "effective"),
                route(GCP_CIDR, "gcp-vpc", "BGP"),
                route(ONPREM_CIDR, "branch-router", "BGP"),
            ],
        ),
        "gcp-vpc": node(
            "gcp",
            [route(GCP_CIDR, "local", "subnet"), route(AZURE_CIDR, "azure-vpn", "BGP")],
            [GCP_CIDR],
        ),
        "branch-router": node(
            "onprem",
            [
                route(ONPREM_CIDR, "local", "connected"),
                route(AZURE_CIDR, "azure-vpn", "BGP"),
            ],
            [ONPREM_CIDR],
        ),
    }
    topology = dict(
        nodes=nodes,
        links=[
            link("azure-spoke", "azure-firewall"),
            link("azure-firewall", "azure-vpn"),
            link("azure-vpn", "azure-spoke"),
            link("azure-vpn", "gcp-vpc", True),
            link("azure-vpn", "branch-router", True),
        ],
        bgp=[
            dict(
                name="azure-gcp",
                local_asn=AZURE_ASN,
                peer_asn=GCP_ASN,
                state="established",
                allowed_prefixes=[GCP_CIDR],
                received_prefixes=[GCP_CIDR],
                mock_public_peers=["192.0.2.10", "198.51.100.10"],
            ),
            dict(
                name="azure-branch",
                local_asn=AZURE_ASN,
                peer_asn=ONPREM_ASN,
                state="established",
                allowed_prefixes=[ONPREM_CIDR],
                received_prefixes=[ONPREM_CIDR],
                mock_public_peers=["192.0.2.10", "203.0.113.10"],
            ),
        ],
        flows=[
            dict(
                name="azure-to-gcp",
                source=AZURE_VM,
                destination=GCP_VM,
                source_node="azure-spoke",
                destination_node="gcp-vpc",
                protocol="TCP",
                port=443,
                required_firewalls=["azure-firewall"],
            ),
            dict(
                name="branch-to-azure",
                source=ONPREM_VM,
                destination=AZURE_VM,
                source_node="branch-router",
                destination_node="azure-spoke",
                protocol="TCP",
                port=443,
                required_firewalls=["azure-firewall"],
            ),
        ],
    )
    baseline = copy.deepcopy(topology)
    # Simulate an incorrect return path bypassing the firewall and a route leak.
    topology["nodes"]["azure-vpn"]["routes"][0]["next"] = "azure-spoke"
    topology["bgp"][0]["received_prefixes"].append("0.0.0.0/0")
    return baseline, topology


if __name__ == "__main__":
    baseline, current = build()
    for filename, snapshot in (("baseline.json", baseline), ("current.json", current)):
        (Path(__file__).parent / filename).write_text(
            json.dumps(snapshot, indent=2) + "\n", encoding="utf-8"
        )
