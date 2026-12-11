"""Optional read-only Azure/GCP REST collector; never runs during demo or tests."""
import argparse
import ipaddress
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote


def stamp():
    return datetime.now(timezone.utc).isoformat()


def part(value):
    # Reject URL syntax; encode a single validated path segment.
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_.()-]{1,128}",value) or value in (".",".."):
        raise ValueError("Invalid resource identifier")
    return quote(value,safe="")


def call(session, method, url, params, headers=None):
    # Fixed HTTPS authorities built by the caller; no arbitrary URLs or redirects.
    response=session.request(method,url,params=params,headers=headers,timeout=(5,20),allow_redirects=False)
    # Azure BGP status can return 202. Do not misinterpret pending data as down.
    if response.status_code!=200:
        return {}
    data=response.json()
    return data if isinstance(data,dict) else {}


def safe_call(*args,**kwargs):
    try:
        return call(*args,**kwargs)
    except Exception:
        # No raw API bodies, URLs, tokens, shared keys or exception text in reports.
        return {}


def unique(rows, predicate):
    matches=[row for row in rows if predicate(row)]
    return matches[0] if len(matches)==1 else {}


def azure_endpoint(session, headers, definition):
    # Select the exact tunnel and local/remote BGP IP pair, not gateway-wide status.
    base="https://management.azure.com/subscriptions/"+part(definition["subscription"])+"/resourceGroups/"+part(definition["resource_group"])+"/providers/Microsoft.Network/"
    params={"api-version":"2025-09-01"}
    connection=safe_call(session,"GET",base+"connections/"+part(definition["connection"]),params,headers)
    tunnel=unique(connection.get("properties",{}).get("tunnelConnectionStatus",[]),
                  lambda x:x.get("tunnel")==definition["tunnel"])
    vpn={"Connected":"up","NotConnected":"down"}.get(tunnel.get("connectionStatus"),"unknown")
    # Azure documents this POST as a status retrieval action, not a config write.
    # We purposely do not follow async operation URLs; 202 remains UNKNOWN.
    bgp=safe_call(session,"POST",base+"virtualNetworkGateways/"+part(definition["gateway"])+"/getBgpPeerStatus",
                  {**params,"peer":str(ipaddress.ip_address(definition["peer_ip"]))},headers)
    peer=unique(bgp.get("value",[]),lambda x:x.get("neighbor")==definition["peer_ip"] and
                x.get("localAddress")==definition["local_ip"])
    bgp_state={"Connected":"established","Idle":"down","Stopped":"down"}.get(peer.get("state"),"unknown")
    return {"timestamp":stamp(),"vpn":vpn,"bgp":bgp_state}


def gcp_endpoint(session, definition):
    base="https://compute.googleapis.com/compute/v1/projects/"+part(definition["project"])+"/regions/"+part(definition["region"])+"/"
    # Request only status; VPN resource responses can contain sensitive fields.
    tunnel=safe_call(session,"GET",base+"vpnTunnels/"+part(definition["tunnel"]),{"fields":"status"})
    state=tunnel.get("status")
    down={"NETWORK_ERROR","AUTHORIZATION_ERROR","NEGOTIATION_FAILURE","FAILED","NO_INCOMING_PACKETS","REJECTED","STOPPED","PEER_IDENTITY_MISMATCH","TS_NARROWING_NOT_ALLOWED"}
    vpn="up" if state=="ESTABLISHED" else "down" if state in down else "unknown"
    status=safe_call(session,"GET",base+"routers/"+part(definition["router"])+"/getRouterStatus",
                     {"fields":"result(bgpPeerStatus(name,linkedVpnTunnel,peerIpAddress,ipAddress,status))"})
    peer=unique(status.get("result",{}).get("bgpPeerStatus",[]),lambda x:
                x.get("name")==definition["peer_name"] and x.get("peerIpAddress")==definition["peer_ip"] and
                x.get("ipAddress")==definition["local_ip"] and
                x.get("linkedVpnTunnel","").rsplit("/",1)[-1]==definition["tunnel"])
    return {"timestamp":stamp(),"vpn":vpn,"bgp":{"UP":"established","DOWN":"down"}.get(peer.get("status"),"unknown")}


def collect(config, observations, azure_read, gcp_read):
    # Probe and on-premises observations come from an approved external collector.
    # Only explicitly mapped cloud endpoints are refreshed with live API data.
    external={p["id"]:p for p in observations["paths"]}
    result=[]
    for path in config["paths"]:
        previous=external.get(path["id"],{})
        row={"id":path["id"],"endpoints":{}}
        if "probe" in previous:
            row["probe"]=previous["probe"]
        for side in path["endpoints"]:
            definition=config["cloud_endpoints"].get(side)
            if not definition:
                if side in config.get("external_endpoints",[]) and side in previous.get("endpoints",{}):
                    row["endpoints"][side]=previous["endpoints"][side]
                continue
            try:
                reader={"azure":azure_read,"gcp":gcp_read}[definition["provider"]]
                row["endpoints"][side]=reader(definition)
            except Exception:
                row["endpoints"][side]={"timestamp":stamp(),"vpn":"unknown","bgp":"unknown"}
        result.append(row)
    return {"timestamp":stamp(),"paths":result}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live",action="store_true",required=True,help="Explicit authorization to read configured cloud resources")
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--observations",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    try:
        import requests
        import google.auth
        from google.auth.transport.requests import AuthorizedSession
        from azure.identity import AzureCliCredential
        config=json.loads(a.config.read_text(encoding="utf-8-sig"))
        observations=json.loads(a.observations.read_text(encoding="utf-8-sig"))
        # Use only an approved current Azure CLI identity and Google ADC.
        # No embedded credentials; explicit subscription is used for Azure token scope.
        credential=AzureCliCredential(subscription=config["azure_subscription"])
        google_credentials,_=google.auth.default(scopes=["https://www.googleapis.com/auth/compute.readonly"])
        with requests.Session() as azure_session, AuthorizedSession(google_credentials) as gcp_session:
            token=credential.get_token("https://management.azure.com/.default").token
            report=collect(config,observations,lambda d:azure_endpoint(azure_session,{"Authorization":"Bearer "+token},d),
                           lambda d:gcp_endpoint(gcp_session,d))
        credential.close()
        with a.output.open("x",encoding="utf-8") as file:
            json.dump(report,file,indent=2)
        return 2 if any(v.get("vpn")=="unknown" or v.get("bgp")=="unknown"
                        for row in report["paths"] for v in row["endpoints"].values()) else 0
    except Exception:
        print("Collection failed; verify approved identity, configuration, dependencies and output path.",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())

