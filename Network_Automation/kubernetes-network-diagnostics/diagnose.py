"""Read-only Kubernetes network diagnostics. Run with python diagnose.py --help."""

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path


def finding(report, check, status, resource, detail, next_step=""):
    report["findings"].append(
        dict(
            check=check,
            status=status,
            resource=resource,
            detail=detail,
            next_step=next_step,
        )
    )


def ready(obj):
    return any(
        c.get("type") == "Ready" and c.get("status") == "True"
        for c in obj.get("status", {}).get("conditions", [])
    )


def name(obj):
    return obj["metadata"]["name"]


def endpoints(service, slices):
    """Join by namespace-local service-name label; count endpoints, not IPs."""
    matched = [
        s
        for s in slices
        if s["metadata"].get("labels", {}).get("kubernetes.io/service-name")
        == name(service)
    ]
    entries = [e for s in matched for e in s.get("endpoints", [])]
    usable = [
        e
        for e in entries
        if e.get("addresses")
        and (e.get("conditions") or {}).get("ready") is not False
        and (e.get("conditions") or {}).get("terminating") is not True
    ]
    return len(matched), len(entries), len(usable)


def diagnose(
    fetch,
    context,
    namespace,
    dns_namespace="kube-system",
    dns_service="kube-dns",
    dns_selector="k8s-app=kube-dns",
):
    report = dict(
        schema_version=1,
        timestamp=datetime.now(timezone.utc).isoformat(),
        context=context,
        namespace=namespace,
        findings=[],
    )
    cache = {}

    def read(kind, ns=None, selector=None):
        key = (kind, ns, selector)
        if key not in cache:
            try:
                cache[key] = fetch(kind, ns, selector)
            except Exception as exc:
                # Never print raw API responses, URLs, tokens or exception bodies.
                code = getattr(exc, "status", None)
                detail = (
                    f"API read failed (HTTP {code})"
                    if isinstance(code, int)
                    else "API read failed"
                )
                finding(
                    report,
                    "collection",
                    "UNKNOWN",
                    f"{ns or 'cluster'}/{kind}",
                    detail,
                    "Check credentials, API reachability, RBAC and API availability.",
                )
                cache[key] = None
        return cache[key]

    nodes = read("nodes")
    if nodes is not None:
        if not nodes:
            finding(report, "node", "WARN", "cluster", "No nodes returned.")
        for node in nodes:
            ok = ready(node)
            finding(
                report,
                "node",
                "PASS" if ok else "WARN",
                name(node),
                "Ready" if ok else "Ready condition not True",
                "" if ok else "Inspect node conditions, kubelet and CNI health.",
            )

    pods = read("pods", namespace)
    if pods is not None:
        if not pods:
            finding(report, "pod", "INFO", namespace, "No pods returned.")
        for pod in pods:
            phase = pod.get("status", {}).get("phase", "Unknown")
            deleting = bool(pod["metadata"].get("deletionTimestamp"))
            status = (
                "INFO"
                if phase == "Succeeded" or deleting
                else ("PASS" if phase == "Running" and ready(pod) else "WARN")
            )
            finding(
                report,
                "pod",
                status,
                name(pod),
                f"Phase={phase}; Ready={ready(pod)}; terminating={deleting}",
                "Inspect scheduling, events, probes and CNI."
                if status == "WARN"
                else "",
            )

    services = read("services", namespace)
    slices = read("slices", namespace)
    if services is not None:
        if not services:
            finding(report, "service", "INFO", namespace, "No services returned.")
        for svc in services:
            service_check(report, svc, slices)

    dns_pods = read("pods", dns_namespace, dns_selector)
    dns_services = read("services", dns_namespace)
    dns_slices = read("slices", dns_namespace)
    if dns_pods is not None:
        count = sum(
            ready(p)
            and p.get("status", {}).get("phase") == "Running"
            and not p["metadata"].get("deletionTimestamp")
            for p in dns_pods
        )
        status = "PASS" if dns_pods and count == len(dns_pods) else "WARN"
        finding(
            report,
            "dns-pods",
            status,
            dns_namespace,
            f"{count}/{len(dns_pods)} matching DNS pods ready",
            "Verify DNS labels and component health; this is not a DNS query.",
        )
    if dns_services is not None:
        matches = [s for s in dns_services if name(s) == dns_service]
        if matches:
            service_check(report, matches[0], dns_slices, "dns-service")
        else:
            finding(
                report,
                "dns-service",
                "WARN",
                dns_service,
                "Configured DNS service not found",
                "Verify cluster DNS architecture and service name.",
            )

    policies = read("policies", namespace)
    if policies is not None:
        finding(
            report,
            "policy",
            "INFO",
            namespace,
            f"{len(policies)} network policies found",
            "Inventory only; enforcement and effective traffic permissions are not proven.",
        )
        for policy in policies:
            spec = policy.get("spec", {})
            finding(
                report,
                "policy",
                "INFO",
                name(policy),
                dict(
                    pod_selector=spec.get("podSelector", {}),
                    policy_types=spec.get("policyTypes", []),
                    ingress_rules=len(spec.get("ingress") or []),
                    egress_rules=len(spec.get("egress") or []),
                ),
            )
    report["summary"] = {
        s: sum(f["status"] == s for f in report["findings"])
        for s in ("PASS", "WARN", "UNKNOWN", "INFO")
    }
    return report


def service_check(report, svc, slices, check="service"):
    spec = svc.get("spec", {})
    if spec.get("type") == "ExternalName":
        finding(
            report, check, "INFO", name(svc), "ExternalName: no EndpointSlice expected."
        )
        return
    if slices is None:
        finding(
            report, check, "UNKNOWN", name(svc), "EndpointSlice inventory unavailable."
        )
        return
    total_slices, total, usable = endpoints(svc, slices)
    finding(
        report,
        check,
        "PASS" if usable else "WARN",
        name(svc),
        f"Slices={total_slices}; endpoints={total}; ready/non-terminating={usable}",
        "Check selectors, readiness or manually managed slices."
        if not usable
        else "Endpoint readiness is not proof of connectivity."
        + (
            " publishNotReadyAddresses is enabled."
            if spec.get("publishNotReadyAddresses")
            else ""
        ),
    )


class KubernetesReader:
    """Only these five list operations are available to the diagnostic engine."""

    def __init__(self, api, client, timeout):
        self.api = api
        self.timeout = timeout
        core = client.CoreV1Api(api)
        self.methods = {
            "nodes": core.list_node,
            "pods": core.list_namespaced_pod,
            "services": core.list_namespaced_service,
            "slices": client.DiscoveryV1Api(api).list_namespaced_endpoint_slice,
            "policies": client.NetworkingV1Api(api).list_namespaced_network_policy,
        }

    def __call__(self, kind, namespace=None, selector=None):
        objects = []
        token = None
        while True:
            options = dict(limit=500, _request_timeout=(5, self.timeout))
            if namespace is not None:
                options["namespace"] = namespace
            if selector is not None:
                options["label_selector"] = selector
            if token:
                options["_continue"] = token
            page = self.methods[kind](**options)
            objects.extend(
                self.api.sanitize_for_serialization(item) for item in page.items
            )
            token = page.metadata._continue
            if not token:
                return objects


def demo_reader(kind, namespace=None, selector=None):
    def object_(n, **fields):
        return dict(metadata={"name": n}, **fields)

    def pod(n, ok):
        return object_(
            n,
            status={
                "phase": "Running",
                "conditions": [{"type": "Ready", "status": "True" if ok else "False"}],
            },
        )

    def slice_(svc, ok):
        return {
            "metadata": {
                "name": svc + "-sample",
                "labels": {"kubernetes.io/service-name": svc},
            },
            "endpoints": [{"addresses": ["192.0.2.10"], "conditions": {"ready": ok}}],
        }

    if kind == "nodes":
        return [pod("demo-node", True)]
    if selector:
        return [pod("coredns-demo", True)]
    if namespace == "kube-system":
        return {
            "pods": [pod("coredns-demo", True)],
            "services": [object_("kube-dns")],
            "slices": [slice_("kube-dns", True)],
            "policies": [],
        }[kind]
    return {
        "pods": [pod("web-demo", True), pod("api-demo", False)],
        "services": [object_("web"), object_("api")],
        "slices": [slice_("web", True), slice_("api", False)],
        "policies": [
            object_(
                "example-policy",
                spec={"podSelector": {}, "policyTypes": ["Ingress"], "ingress": []},
            )
        ],
    }[kind]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--demo", action="store_true", help="Offline synthetic data; no SDK needed"
    )
    parser.add_argument(
        "--context", help="Exact kubeconfig context; required in live mode"
    )
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--dns-namespace", default="kube-system")
    parser.add_argument("--dns-service", default="kube-dns")
    parser.add_argument("--dns-selector", default="k8s-app=kube-dns")
    parser.add_argument(
        "--timeout", type=int, default=20, help="Per-request read timeout in seconds"
    )
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument(
        "--output", type=Path, help="Create a new JSON report (never overwrite)"
    )
    args = parser.parse_args(argv)
    if not args.demo and not (args.context and args.context.strip()):
        parser.error("--context is required in live mode")
    if args.demo and (args.context or args.kubeconfig):
        parser.error("--demo cannot be combined with live credentials")
    for value in (args.namespace, args.dns_namespace):
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", value):
            parser.error("namespace must be a valid DNS label")
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    api = None
    try:
        if args.demo:
            fetch = demo_reader
        else:
            from kubernetes import client, config

            api = config.new_client_from_config(
                config_file=str(args.kubeconfig) if args.kubeconfig else None,
                context=args.context,
                persist_config=False,
            )
            if (
                not api.configuration.verify_ssl
                or not api.configuration.host.startswith("https://")
            ):
                raise ValueError("Secure API transport required")
            fetch = KubernetesReader(api, client, args.timeout)
        report = diagnose(
            fetch,
            "OFFLINE-DEMO" if args.demo else args.context,
            args.namespace,
            args.dns_namespace,
            args.dns_service,
            args.dns_selector,
        )
    except Exception:
        print(
            "Unable to initialize diagnostics. Check SDK installation, trusted kubeconfig, context and TLS.",
            file=__import__("sys").stderr,
        )
        return 2
    finally:
        if api is not None:
            api.close()
    encoded = json.dumps(report, indent=2)
    if args.output:
        try:
            with args.output.open("x", encoding="utf-8") as file:
                file.write(encoded + "\n")
        except OSError:
            print(
                "Cannot create report; choose a new writable output path.",
                file=__import__("sys").stderr,
            )
            return 2
    if args.format == "json":
        print(encoded)
    else:
        print(f"Context: {report['context']} | Namespace: {args.namespace}")
        for f in report["findings"]:
            print(f"[{f['status']}] {f['check']}: {f['resource']} - {f['detail']}")
            if f["next_step"]:
                print(f"  Next: {f['next_step']}")
        print("Summary:", report["summary"])
    return 2 if report["summary"]["UNKNOWN"] else 1 if report["summary"]["WARN"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
