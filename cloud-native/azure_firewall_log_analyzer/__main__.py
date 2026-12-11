"""Aggregate the last hour of Azure Firewall structured network-rule logs."""
from cloud_common import *
def firewall_id(value):
    if not re.fullmatch(r"/subscriptions/[0-9a-fA-F-]{36}/resourceGroups/[A-Za-z0-9_.()-]+/providers/Microsoft[.]Network/azureFirewalls/[A-Za-z0-9_.-]+",value,re.I):raise argparse.ArgumentTypeError("Explicit Azure Firewall resource ID required.")
    return value
def analyze(data):
    # Azure CLI may return tables with column descriptors or flattened row objects.
    if isinstance(data,dict):
        tables=data.get("tables",[])
        if len(tables)!=1:raise ValueError("Unexpected query table count.")
        t=tables[0];columns=[c["name"] for c in t["columns"]]
        data=[dict(zip(columns,row)) for row in t["rows"]]
    if not isinstance(data,list):raise ValueError("Unexpected query response.")
    reports=[]
    for row in data:
        total,denied=row["Total"],row["Denied"]
        if type(total)!=int or type(denied)!=int or not 0<=denied<=total:raise ValueError("Invalid counts.")
        reports.append({"protocol":row["Protocol"],"total":total,"denied":denied})
    total=sum(r["total"] for r in reports)
    return {"status":"NO_EVIDENCE" if not total else "REVIEW","protocol_counts":reports,"limitation":"Network-rule log evidence only; no rows may mean absent logging or no traffic. Does not inspect application/DNAT rules."}
def main():
    p=parser(__doc__);p.add_argument("--workspace",type=token);p.add_argument("--firewall-id",type=firewall_id);p.add_argument("--subscription",type=token);a=p.parse_args()
    if not a.fixture and not all((a.workspace,a.firewall_id,a.subscription)):p.error("Explicit workspace GUID, firewall resource ID and subscription required.")
    if not a.fixture and (not re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",a.workspace) or a.firewall_id.split("/")[2].lower()!=a.subscription.lower()):
        p.error("Workspace GUID and matching explicit subscription UUID required.")
    try:
        query=f"AZFWNetworkRule | where TimeGenerated > ago(1h) | where _ResourceId =~ '{a.firewall_id}' | summarize Total=count(), Denied=countif(Action =~ 'Deny') by Protocol"
        cmd=["az","monitor","log-analytics","query","--workspace",a.workspace,"--subscription",a.subscription,"--analytics-query",query,"--timespan","PT1H","--output","json","--only-show-errors"]
        out=analyze(load(a,cmd));emit(out);return 0 if out["status"]=="REVIEW" else 1
    except Exception:return error()
if __name__=="__main__":raise SystemExit(main())
