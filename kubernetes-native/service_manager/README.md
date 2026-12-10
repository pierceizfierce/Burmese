# Kubernetes Service Manager


    Create an internal ClusterIP service and map a stable port to a selected lab workload.

    ## Quick start

    Run from the parent `kubernetes-native` directory. For offline tests, no SDK is required.
    For live API operations, install the pinned SDK in an isolated environment:
    ```bash
    python -m pip install -r requirements.txt
    python -m service_manager --namespace atlas-demo --name web --selector web
    ```

    For server admission dry-run, add `--mode dry-run --context atlas-lab --kubeconfig /your/private/kubeconfig`.
For an explicit write, use `--mode apply --confirm-context atlas-lab` with the same context and kubeconfig.
Pod/deployment creation requires `--image "$APP_IMAGE"` where APP_IMAGE is a reviewed immutable digest.
Use an existing namespace and compatible image. Do not run the placeholder image.

    ## Behavior and constraints

    The selector includes both app and managed-by labels. It is intentionally ClusterIP-only: no public LoadBalancer or NodePort. Replace an existing service only after separate review; duplicate create returns a conflict.

    Exit codes: 0 accepted/ready, 1 diagnostic non-ready result, 2 input/API failure.
    The mock/unit suite is run via `python -B -m unittest -v` in the parent directory.
    No real cluster was accessed for this project.

    See [security](SECURITY.md), [RBAC example](rbac-role.example.yaml).
