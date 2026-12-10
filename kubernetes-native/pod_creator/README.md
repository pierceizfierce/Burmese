# Kubernetes Pod Creator


    Create one standalone restricted Pod via CoreV1Api. Use this for targeted test workloads, not resilient long-running services.

    ## Quick start

    Run from the parent `kubernetes-native` directory. For offline tests, no SDK is required.
    For live API operations, install the pinned SDK in an isolated environment:
    ```bash
    python -m pip install -r requirements.txt
    python -m pod_creator --namespace atlas-demo --name web
    ```

    For server admission dry-run, add `--mode dry-run --context atlas-lab --kubeconfig /your/private/kubeconfig`.
For an explicit write, use `--mode apply --confirm-context atlas-lab` with the same context and kubeconfig.
Pod/deployment creation requires `--image "$APP_IMAGE"` where APP_IMAGE is a reviewed immutable digest.
Use an existing namespace and compatible image. Do not run the placeholder image.

    ## Behavior and constraints

    Create uses POST; a duplicate name returns conflict rather than overwriting. For durable workloads use Deployment. The image must run as UID/GID 101, support a read-only root filesystem, use /tmp for writable data, and listen on TCP 8080.

    Exit codes: 0 accepted/ready, 1 diagnostic non-ready result, 2 input/API failure.
    The mock/unit suite is run via `python -B -m unittest -v` in the parent directory.
    No real cluster was accessed for this project.

    See [security](SECURITY.md), [RBAC example](rbac-role.example.yaml).
