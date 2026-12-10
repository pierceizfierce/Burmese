"""Shared Kubernetes client safety and manifest helpers (no implicit live context)."""
import argparse
import json
import re
from contextlib import contextmanager

NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
TIMEOUT = (5, 30)  # connect and read timeouts; mutation retries are intentionally avoided.

def dns_label(value):
    if not NAME_RE.fullmatch(value):
        raise argparse.ArgumentTypeError("Use a lowercase Kubernetes DNS label (1-63 characters).")
    return value

def port(value):
    n = int(value)
    if not 1 <= n <= 65535:
        raise argparse.ArgumentTypeError("Port must be between 1 and 65535.")
    return n

def container_port(value):
    n = port(value)
    if n < 1024:
        raise argparse.ArgumentTypeError("Non-root containers must use an unprivileged port (1024-65535).")
    return n

def replicas(value):
    n = int(value)
    if not 1 <= n <= 10:
        raise argparse.ArgumentTypeError("Lab replica count must be 1-10.")
    return n

def parser(description, read_only=False):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--namespace", required=True, type=dns_label)
    p.add_argument("--name", required=True, type=dns_label)
    p.add_argument("--kubeconfig", help="Explicit trusted kubeconfig file; no default context.")
    p.add_argument("--context", help="Explicit context name within that file.")
    if not read_only:
        p.add_argument("--mode", choices=["render", "dry-run", "apply"], default="render")
        p.add_argument("--confirm-context", help="Must match --context exactly for apply.")
    return p

def image_args(p):
    p.add_argument("--image", default="registry.example.invalid/team/web:v1",
                   help="Reviewed image reference; use immutable digest for live creation.")
    p.add_argument("--port", type=container_port, default=8080)

def validate_target(args, parser_obj, *, read_only=False):
    if not read_only and args.namespace in {"kube-system", "kube-public", "kube-node-lease"}:
        parser_obj.error("Mutation tools refuse protected Kubernetes system namespaces.")
    if not read_only and args.mode == "render":
        return
    if not args.kubeconfig or not args.context:
        parser_obj.error("Live access requires explicit --kubeconfig and --context.")
    if not read_only and args.mode == "apply" and args.confirm_context != args.context:
        parser_obj.error("Apply requires --confirm-context matching --context.")
    if not read_only and hasattr(args, "image") and args.mode != "render":
        if ".invalid/" in args.image or not re.search(r"@sha256:[0-9a-f]{64}$", args.image):
            parser_obj.error("Live dry-run/apply requires a reviewed SHA-256 image digest.")

@contextmanager
def api_client(args):
    """Load the specified context, verify TLS, and close HTTP resources."""
    from kubernetes import client, config
    contexts, _ = config.list_kube_config_contexts(config_file=args.kubeconfig)
    if args.context not in {entry["name"] for entry in contexts or []}:
        raise ValueError("Requested context does not exist.")
    cfg = client.Configuration()
    config.load_kube_config(config_file=args.kubeconfig, context=args.context,
                            client_configuration=cfg, persist_config=False)
    if not cfg.verify_ssl or not cfg.host.lower().startswith("https://"):
        raise ValueError("Refusing insecure Kubernetes API configuration.")
    # A supplied kubeconfig may invoke an auth plugin. Only use a trusted file.
    with client.ApiClient(configuration=cfg) as api:
        yield client, api

def emit(obj):
    print(json.dumps(obj, indent=2, sort_keys=True))

def report_error(exc):
    # Never emit API exception bodies: admissions can include sensitive resource details.
    status = getattr(exc, "status", None)
    hints = {401: "Authentication failed", 403: "RBAC denied the operation",
             404: "Resource or namespace not found", 409: "Already exists or conflicting update",
             422: "API rejected the manifest", 429: "API throttled the request"}
    emit({"status": "error", "http_status": status,
          "message": hints.get(status, "Check trusted kubeconfig, connectivity, SDK version, and API policy.")})
    return 2

def metadata(args, label=None):
    return {"name": args.name, "namespace": args.namespace,
            "labels": {"app": label or args.name, "managed-by": "atlas-lab"}}

def pod_spec(args):
    # Restrict privileges and bound resource consumption; image must support non-root + /tmp.
    return {
        "automountServiceAccountToken": False,
        "securityContext": {"runAsNonRoot": True, "runAsUser": 101,
                            "runAsGroup": 101, "fsGroup": 101,
                            "seccompProfile": {"type": "RuntimeDefault"}},
        "containers": [{
            "name": "web", "image": args.image, "imagePullPolicy": "IfNotPresent",
            "ports": [{"name": "http", "containerPort": args.port}],
            "securityContext": {"allowPrivilegeEscalation": False,
                                "readOnlyRootFilesystem": True,
                                "capabilities": {"drop": ["ALL"]}},
            "resources": {"requests": {"cpu": "50m", "memory": "64Mi"},
                          "limits": {"cpu": "250m", "memory": "128Mi"}},
            "readinessProbe": {"tcpSocket": {"port": args.port},
                               "initialDelaySeconds": 2, "periodSeconds": 5},
            "volumeMounts": [{"name": "tmp", "mountPath": "/tmp"}]
        }],
        "volumes": [{"name": "tmp", "emptyDir": {"sizeLimit": "64Mi"}}],
    }

def create(args, manifest, client_factory, method):
    """Render locally or call one explicit create API with optional server dry-run."""
    if args.mode == "render":
        emit(manifest)
        return 0
    try:
        with api_client(args) as (client, api):
            result = getattr(getattr(client, client_factory)(api), method)(
                namespace=args.namespace, body=manifest,
                dry_run="All" if args.mode == "dry-run" else None,
                _request_timeout=TIMEOUT)
        emit({"mode": args.mode, "name": result.metadata.name,
              "namespace": args.namespace, "status": "accepted"})
        return 0
    except Exception as exc:
        return report_error(exc)
