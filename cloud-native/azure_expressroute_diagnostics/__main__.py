"""Review an existing ExpressRoute circuit and its private peering configuration."""
from cloud_common import *
def analyze(data):
    private=[p for p in data.get("peerings",[]) if p.get("peeringType")=="AzurePrivatePeering"]
    checks={"circuit_enabled":data.get("circuitProvisioningState")=="Enabled",
            "provider_provisioned":data.get("serviceProviderProvisioningState")=="Provisioned",
            "resource_succeeded":data.get("provisioningState")=="Succeeded",
            "private_peering_enabled":len(private)==1 and private[0].get("state")=="Enabled"}
    return {"checks":checks,"healthy":all(checks.values()),"limitation":"Configuration only; inspect primary/secondary BGP paths, provider circuit telemetry and data plane separately."}
def main():
    p=parser(__doc__);azure_args(p);a=p.parse_args();az_target(p,a)
    try:
        out=analyze(load(a,az_command(a,"express-route","show") if not a.fixture else []));emit(out);return 0 if out["healthy"] else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
