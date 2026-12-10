"""Create a bounded, non-root Pod in an explicitly selected namespace."""
from kube_common import parser, image_args, validate_target, metadata, pod_spec, create

def manifest(args):
    spec = pod_spec(args)
    spec["restartPolicy"] = "Always"
    return {"apiVersion": "v1", "kind": "Pod", "metadata": metadata(args), "spec": spec}

def main():
    p = parser(__doc__)
    image_args(p)
    args = p.parse_args()
    validate_target(args, p)
    return create(args, manifest(args), "CoreV1Api", "create_namespaced_pod")

if __name__ == "__main__":
    raise SystemExit(main())
