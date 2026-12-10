# Kubernetes Deployment Manager


    Create a rolling Deployment and scale an existing lab-labeled Deployment using the Scale subresource.

    ## Quick start

    Run from the parent `kubernetes-native` directory. For offline tests, no SDK is required.
    For live API operations, install the pinned SDK in an isolated environment:
    ```bash
    python -m pip install -r requirements.txt
    python -m deployment_manager --namespace atlas-demo --name web --replicas 2
    ```

    For server admission dry-run, add `--mode dry-run --context atlas-lab --kubeconfig /your/private/kubeconfig`.
For an explicit write, use `--mode apply --confirm-context atlas-lab` with the same context and kubeconfig.
Pod/deployment creation requires `--image "$APP_IMAGE"` where APP_IMAGE is a reviewed immutable digest.
Use an existing namespace and compatible image. Do not run the placeholder image.

    ## Behavior and constraints

    Creating is deliberately create-only. For scaling add --action scale --replicas 3; an ownership label check and resourceVersion are used before patching. The label is an operational guard rather than authorization. The API accepts a request before workload readiness is guaranteed. Check rollout separately.

    Exit codes: 0 accepted/ready, 1 diagnostic non-ready result, 2 input/API failure.
    The mock/unit suite is run via `python -B -m unittest -v` in the parent directory.
    No real cluster was accessed for this project.

    See [security](SECURITY.md), [RBAC example](rbac-role.example.yaml).
