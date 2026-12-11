"""Create an internal ClusterIP Service; never expose a public load balancer."""
from kube_common import parser, dns_label, port, validate_target, metadata, create

def manifest(args):
    return {"apiVersion": "v1", "kind": "Service", "metadata": metadata(args),
            "spec": {"type": "ClusterIP", "selector": {"app": args.selector,
                                                       "managed-by": "atlas-lab"},
                     "ports": [{"name": "http", "protocol": "TCP", "port": args.port,
                                "targetPort": args.target_port}]}}

def main():
    p = parser(__doc__)
    p.add_argument("--selector", required=True, type=dns_label)
    p.add_argument("--port", type=port, default=80)
    p.add_argument("--target-port", type=port, default=8080)
    args = p.parse_args()
    validate_target(args, p)
    return create(args, manifest(args), "CoreV1Api", "create_namespaced_service")

if __name__ == "__main__":
    raise SystemExit(main())
