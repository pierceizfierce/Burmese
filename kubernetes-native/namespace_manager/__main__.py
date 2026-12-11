"""Create or inspect an explicit Kubernetes namespace with restricted Pod Security admission."""
import argparse
import re
from kube_common import api_client, dns_label, emit, report_error, TIMEOUT

def manifest(name, version):
    labels = {f"pod-security.kubernetes.io/{mode}": "restricted"
              for mode in ("enforce", "warn", "audit")}
    labels.update({f"pod-security.kubernetes.io/{mode}-version": version
                   for mode in ("enforce", "warn", "audit")})
    labels["managed-by"] = "atlas-lab"
    return {"apiVersion":"v1","kind":"Namespace",
            "metadata":{"name":name,"labels":labels}}

def parse(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--name", required=True, type=dns_label)
    p.add_argument("--mode", choices=("render","read","dry-run","apply"), default="render")
    p.add_argument("--context")
    p.add_argument("--kubeconfig")
    p.add_argument("--confirm-context")
    p.add_argument("--pod-security-version", default="v1.34")
    a=p.parse_args(argv)
    if not re.fullmatch(r"v1\.[0-9]{1,2}",a.pod_security_version):
        p.error("Use a pinned Kubernetes minor version such as v1.34.")
    if a.mode != "read" and (a.name=="default" or a.name.startswith("kube-")):
        p.error("Refusing to create or modify protected namespaces.")
    if a.mode != "render" and not (a.context and a.kubeconfig):
        p.error("Explicit trusted kubeconfig and context required.")
    if a.mode=="apply" and a.confirm_context!=a.context:
        p.error("Apply requires exact context confirmation.")
    return a

def execute(a):
    definition=manifest(a.name,a.pod_security_version)
    if a.mode=="render":
        emit(definition)
        return 0
    try:
        with api_client(a) as (sdk,api):
            core=sdk.CoreV1Api(api)
            if a.mode=="read":
                ns=core.read_namespace(a.name,_request_timeout=TIMEOUT)
                emit({"name":ns.metadata.name,"phase":ns.status.phase})
            else:
                # Create-only: a conflicting existing namespace is not silently relabeled.
                result=core.create_namespace(definition,dry_run="All" if a.mode=="dry-run" else None,
                                             _request_timeout=TIMEOUT)
                emit({"name":result.metadata.name,"mode":a.mode,"status":"accepted"})
        return 0
    except Exception as exc:
        return report_error(exc)

if __name__=="__main__":
    raise SystemExit(execute(parse()))
