# Manifest walkthrough

1. build_lab.py sets the namespace, mock ports and versioned container image.
2. A default deny policy isolates ingress and egress for every lab pod.
3. flow() produces two explicit policies for each allowed path because source egress and destination ingress both matter.
4. DNS egress uses a combined namespace and pod selector, TCP/UDP 53. NodeLocal DNS and provider-specific implementation may require a different approved policy.
5. Deployments use nonroot identity, read-only root, no service-account token and emptyDir scratch files. ClusterIP Services select matching labels.
6. tests/test_lab.py models only the intended same-namespace selector subset, along with manifest equality and pod settings.

## Packet-flow exercise
Client->Web:8080 should pass; Web->App:8443 should pass; App->DB:5432 should pass; Web->DB:5432 should fail. Compare pod labels, EndpointSlices, DNS and readiness before testing negative traffic. Ports are simulated HTTP services, not TLS/PostgreSQL. Apply only in an authorized disposable lab after verifying CNI and image digest.
