"""Generate a small secure three-tier Kubernetes lab (no deployment)."""

import json
from pathlib import Path

NS = "atlas-net-lab"
PORTS = {"web": 8080, "app": 8443, "db": 5432}
IMAGE = "busybox:1.36.1"


def obj(kind, name, spec, version="v1"):
    return {
        "apiVersion": version,
        "kind": kind,
        "metadata": {"name": name, "namespace": NS},
        "spec": spec,
    }


def selector(role):
    return {"matchLabels": {"role": role}}


def peer(role):
    return {"podSelector": selector(role)}


def policy(name, role, kind, rules):
    # Ingress and egress are independent. Each selected rule is additive.
    return obj(
        "NetworkPolicy",
        name,
        {
            "podSelector": selector(role) if role else {},
            "policyTypes": [kind],
            kind.lower(): rules,
        },
        "networking.k8s.io/v1",
    )


def flow(src, dst, port):
    p = [{"protocol": "TCP", "port": port}]
    return [
        policy(
            src + "-to-" + dst + "-egress",
            src,
            "Egress",
            [{"to": [peer(dst)], "ports": p}],
        ),
        policy(
            src + "-to-" + dst + "-ingress",
            dst,
            "Ingress",
            [{"from": [peer(src)], "ports": p}],
        ),
    ]


def build():
    items = [
        {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {
                "name": NS,
                "labels": {"pod-security.kubernetes.io/enforce": "restricted"},
            },
        }
    ]
    items.append(
        obj(
            "NetworkPolicy",
            "default-deny",
            {"podSelector": {}, "policyTypes": ["Ingress", "Egress"]},
            "networking.k8s.io/v1",
        )
    )
    # DNS egress is deliberately constrained to expected CoreDNS labels and both protocols.
    items.append(
        policy(
            "allow-dns",
            None,
            "Egress",
            [
                {
                    "to": [
                        {
                            "namespaceSelector": {
                                "matchLabels": {
                                    "kubernetes.io/metadata.name": "kube-system"
                                }
                            },
                            "podSelector": {"matchLabels": {"k8s-app": "kube-dns"}},
                        }
                    ],
                    "ports": [
                        {"protocol": "UDP", "port": 53},
                        {"protocol": "TCP", "port": 53},
                    ],
                }
            ],
        )
    )
    for src, dst in (("client", "web"), ("web", "app"), ("app", "db")):
        items.extend(flow(src, dst, PORTS[dst]))
    for role in ("client", "web", "app", "db"):
        labels = {"role": role}
        container = {
            "name": role,
            "image": IMAGE,
            "imagePullPolicy": "IfNotPresent",
            "securityContext": {
                "allowPrivilegeEscalation": False,
                "readOnlyRootFilesystem": True,
                "capabilities": {"drop": ["ALL"]},
            },
            "resources": {
                "requests": {"cpu": "10m", "memory": "16Mi"},
                "limits": {"cpu": "100m", "memory": "64Mi"},
            },
        }
        pod = {
            "automountServiceAccountToken": False,
            "securityContext": {
                "runAsNonRoot": True,
                "runAsUser": 10001,
                "runAsGroup": 10001,
                "fsGroup": 10001,
                "seccompProfile": {"type": "RuntimeDefault"},
            },
            "containers": [container],
        }
        if role == "client":
            container["command"] = ["sleep", "3600"]
        else:
            port = PORTS[role]
            # HTTP echo listeners on mock application ports, not a real database/TLS server.
            container.update(
                command=[
                    "sh",
                    "-c",
                    f"printf 'atlas-{role}\\n' > /work/index.html; exec httpd -f -p {port} -h /work",
                ],
                ports=[{"containerPort": port}],
                volumeMounts=[{"name": "scratch", "mountPath": "/work"}],
                readinessProbe={
                    "httpGet": {"path": "/", "port": port},
                    "periodSeconds": 5,
                },
            )
            pod["volumes"] = [{"name": "scratch", "emptyDir": {}}]
            items.append(
                obj(
                    "Service",
                    role,
                    {
                        "type": "ClusterIP",
                        "selector": labels,
                        "ports": [
                            {"port": port, "targetPort": port, "protocol": "TCP"}
                        ],
                    },
                )
            )
        items.append(
            obj(
                "Deployment",
                role,
                {
                    "replicas": 1,
                    "selector": {"matchLabels": labels},
                    "template": {"metadata": {"labels": labels}, "spec": pod},
                },
                "apps/v1",
            )
        )
    return {"apiVersion": "v1", "kind": "List", "items": items}


if __name__ == "__main__":
    path = Path(__file__).parent / "lab.json"
    path.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
