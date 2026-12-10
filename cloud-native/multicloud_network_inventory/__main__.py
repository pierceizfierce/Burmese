"""Collect bounded Azure VNet and GCP subnetwork inventories, returning counts only."""
from batch6_common import *
def analyze(data):
    azure=bounded(data["azure"]);gcp=bounded(data["gcp"]);rr=ranges(data)
    return {"azure_vnets":len(azure),"azure_subnets":sum(len(x.get("subnets") or []) for x in azure),
            "gcp_subnets":len(gcp),"gcp_vpcs_observed":len({x["network"] for x in gcp}),
            "address_ranges":len(rr),"status":"INVENTORY" if azure and gcp else "PARTIAL","limitation":"Only declared scopes, VPCs with observed subnets, no credentials or full topology."}
def main():
    p=parser(__doc__);pair_args(p);a=p.parse_args();require_pair(p,a)
    try:
        out=analyze(inventories(a));emit(out);return 0 if out["status"]=="INVENTORY" else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
