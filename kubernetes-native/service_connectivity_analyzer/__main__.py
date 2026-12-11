"""Read one Service and its EndpointSlices; distinguish readiness from actual reachability."""
from kube_common import parser, validate_target, api_client, report_error, emit, TIMEOUT

def analyze(service, slices):
    # Count unique endpoint IPs; do not report addresses or credentials.
    ready, seen = set(), set()
    for item in slices:
        for endpoint in item.endpoints or []:
            conditions = endpoint.conditions
            for address in endpoint.addresses or []:
                seen.add(address)
                # Unknown conditions are not counted as ready (conservative).
                if (conditions and conditions.ready is True
                        and conditions.terminating is not True):
                    ready.add(address)
    external = service.spec.type == "ExternalName"
    not_ready_publish = service.spec.publish_not_ready_addresses is True
    return {"service": service.metadata.name, "type": service.spec.type,
            "endpoint_addresses": len(seen), "ready_addresses": len(ready),
            "selector_present": bool(service.spec.selector),
            "publish_not_ready_addresses": not_ready_publish,
            "status": "NOT_APPLICABLE" if external else (
                "UNKNOWN" if not_ready_publish else "READY_ENDPOINTS" if ready else "NO_READY_ENDPOINTS"),
            "limitation": "API readiness evidence only; DNS, policy and packet forwarding are not tested."}

def collect(discovery, args):
    token, pages, slices = None, 0, []
    while True:
        page = discovery.list_namespaced_endpoint_slice(
            args.namespace, label_selector=f"kubernetes.io/service-name={args.name}",
            limit=100, _continue=token, _request_timeout=TIMEOUT)
        slices.extend(page.items or [])
        token = page.metadata._continue
        pages += 1
        if not token:
            return slices
        if pages >= 100:
            raise ValueError("Pagination limit exceeded; incomplete evidence.")

def main():
    p = parser(__doc__, read_only=True)
    args = p.parse_args()
    validate_target(args, p, read_only=True)
    try:
        with api_client(args) as (client, api):
            service = client.CoreV1Api(api).read_namespaced_service(
                args.name, args.namespace, _request_timeout=TIMEOUT)
            slices = collect(client.DiscoveryV1Api(api), args)
        result = analyze(service, slices)
        emit(result)
        return 0 if result["status"] == "READY_ENDPOINTS" else 1
    except Exception as exc:
        return report_error(exc)

if __name__ == "__main__":
    raise SystemExit(main())
