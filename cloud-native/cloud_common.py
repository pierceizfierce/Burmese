"""Bounded read-only CLI invocation; never print tokens or raw CLI errors."""
import argparse,ipaddress,json,re,subprocess
from pathlib import Path
def token(v):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.()-]{0,126}",v):raise argparse.ArgumentTypeError("Invalid target identifier.")
    return v
def address(v):return ipaddress.ip_address(v)
def rows(data):
    if isinstance(data,dict):data=data.get("value")
    if not isinstance(data,list):raise ValueError("Unexpected API response shape.")
    return data
def parser(title):
    p=argparse.ArgumentParser(description=title)
    p.add_argument("--fixture",type=Path,help="Read synthetic JSON instead of making a cloud API call.")
    return p
def azure_args(p):
    p.add_argument("--subscription",type=token);p.add_argument("--resource-group",type=token);p.add_argument("--name",type=token)
def az_target(p,a):
    if not a.fixture and not all((a.subscription,a.resource_group,a.name)):p.error("Explicit subscription, resource group and resource name required.")
def az_command(a,*command):
    return ["az","network",*command,"--subscription",a.subscription,"--resource-group",a.resource_group,"--name",a.name,"--output","json","--only-show-errors"]
def load(a,command):
    if a.fixture:
        return json.loads(a.fixture.read_text(encoding="utf-8"))
    result=subprocess.run(command,check=False,capture_output=True,text=True,timeout=120)
    if result.returncode:raise RuntimeError("Cloud CLI failed.")
    return json.loads(result.stdout)
def emit(result):
    print(json.dumps(result,indent=2,sort_keys=True));return 0
def error():
    print(json.dumps({"status":"ERROR","message":"Check input, CLI installation/authentication, permissions and API availability."}));return 2
