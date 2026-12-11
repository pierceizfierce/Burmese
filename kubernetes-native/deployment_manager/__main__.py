"""Create a rolling Deployment, or explicitly scale an existing lab-owned Deployment."""
from kube_common import (parser, image_args, validate_target, metadata, pod_spec, create,
                         api_client, report_error, emit, replicas, TIMEOUT)

def manifest(args):
    labels = {"app": args.name, "managed-by": "atlas-lab"}
    return {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": metadata(args),
            "spec": {"replicas": args.replicas, "selector": {"matchLabels": labels},
                     "strategy": {"type": "RollingUpdate", "rollingUpdate": {
                         "maxUnavailable": 0, "maxSurge": 1}},
                     "progressDeadlineSeconds": 300,
                     "template": {"metadata": {"labels": labels}, "spec": pod_spec(args)}}}

def scale(args):
    # Read ownership and resource version before optimistic-concurrency update.
    if args.mode == "render":
        emit({"apiVersion": "autoscaling/v1", "kind": "Scale",
              "metadata": metadata(args), "spec": {"replicas": args.replicas}})
        return 0
    try:
        with api_client(args) as (client, api):
            apps = client.AppsV1Api(api)
            owned = apps.read_namespaced_deployment(args.name, args.namespace,
                                                    _request_timeout=TIMEOUT)
            if (owned.metadata.labels or {}).get("managed-by") != "atlas-lab":
                raise ValueError("Not a lab-owned Deployment.")
            # Scale subresource avoids replacing pod templates or other deployment fields.
            body = {"metadata": {"resourceVersion": owned.metadata.resource_version},
                    "spec": {"replicas": args.replicas}}
            result = apps.patch_namespaced_deployment_scale(
                args.name, args.namespace, body, dry_run="All" if args.mode == "dry-run" else None,
                _request_timeout=TIMEOUT)
            emit({"mode": args.mode, "name": args.name, "replicas": result.spec.replicas})
            return 0
    except Exception as exc:
        return report_error(exc)

def main():
    p = parser(__doc__)
    image_args(p)
    p.add_argument("--action", choices=["create", "scale"], default="create")
    p.add_argument("--replicas", type=replicas, default=2)
    args = p.parse_args()
    # Scaling does not use an image. Creation performs digest validation.
    if args.action == "scale":
        del args.image
    validate_target(args, p)
    if args.action == "scale":
        return scale(args)
    return create(args, manifest(args), "AppsV1Api", "create_namespaced_deployment")

if __name__ == "__main__":
    raise SystemExit(main())
