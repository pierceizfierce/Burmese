# Azure–GCP Route Table Comparator

Compare exact active Azure NIC and GCP static/subnet/peering prefixes, reporting shared and unique ranges. Live --subscription --resource-group --name (NIC) --project --network; Azure NIC diagnostic action and compute.routes.list required. No dynamic GCP paths, route precedence, next-hop equivalence or packet validation.

From cloud-native run mock: `python -m azure_gcp_route_comparator --fixture azure_gcp_route_comparator/mock.json --project atlas-example-lab --network atlas-vpc`. Then `python -B -m unittest -v`. Omit fixture only to run explicitly approved live diagnostic. Exit 1 indicates unfavorable/unknown evidence, 2 invalid/API error.
