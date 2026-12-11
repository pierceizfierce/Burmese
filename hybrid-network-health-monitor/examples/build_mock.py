"""Build fictional hybrid inventory and historical telemetry snapshots."""
import json
from copy import deepcopy
from pathlib import Path

AZURE_BGP = "169.254.21.1"
GCP_BGP = "169.254.21.2"
BRANCH_BGP = "169.254.21.6"
AZURE_ASN, GCP_ASN, BRANCH_ASN = 65515,64514,64520
PATHS=[
    dict(id="azure-gcp-primary",domains=["azure","gcp"],endpoints=["azure-primary","gcp-primary"]),
    dict(id="azure-gcp-secondary",domains=["azure","gcp"],endpoints=["azure-secondary","gcp-secondary"]),
    dict(id="azure-branch",domains=["azure","onprem"],endpoints=["azure-branch","branch-router"]),
]
CONFIG=dict(paths=PATHS,redundancy_groups=[dict(id="azure-gcp-ha",paths=[p["id"] for p in PATHS[:2]])],
            max_age_seconds=300,latency_warn_ms=100,loss_warn_percent=2,confirmations=2,
            mock_inventory={"azure_bgp":AZURE_BGP,"gcp_bgp":GCP_BGP,"branch_bgp":BRANCH_BGP,
                            "asns":[AZURE_ASN,GCP_ASN,BRANCH_ASN],
                            "azure_prefix":"10.20.0.0/16","gcp_prefix":"10.30.0.0/16","branch_prefix":"10.10.0.0/16"})


def sample(minute,fault=False):
    stamp=f"2026-12-09T12:{minute:02}:00Z"
    rows=[]
    for definition in PATHS:
        row=dict(id=definition["id"],endpoints={e:dict(timestamp=stamp,vpn="up",bgp="established")
                                                for e in definition["endpoints"]},
                 probe=dict(timestamp=stamp,latency_ms=35,loss_percent=0))
        if fault and row["id"]=="azure-gcp-secondary":
            row["endpoints"]["gcp-secondary"]["vpn"]="down"
            row["endpoints"]["gcp-secondary"]["bgp"]="down"
            row["probe"]={"timestamp":stamp,"loss_percent":100}
        if fault and row["id"]=="azure-branch":
            row["probe"].update(latency_ms=140,loss_percent=3)
        rows.append(row)
    return dict(timestamp=stamp,paths=rows)


if __name__=="__main__":
    base=Path(__file__).parent
    for filename,value in (("config.json",CONFIG),("snapshots.json",[sample(i, i in (2,3)) for i in range(6)])):
        (base/filename).write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")

