# GCP VPC Route Analyzer

Reads non-dynamic project routes, filters exact VPC and matching destination CIDRs, orders candidates by prefix and priority. Tag applicability and dynamic/policy-based routes need separate evaluation. Bounded inventory fails if capped. Requires compute.routes.list. Example: `python -m gcp_vpc_routes --fixture gcp_vpc_routes/mock.json --project atlas-example-lab --network atlas-vpc --destination 10.90.10.7`. Live: omit fixture, use approved project.

From cloud-native: `python -B -m unittest -v`. Exit 0 favorable evidence, 1 unfavorable/unknown, 2 input/API error. Synthetic fixtures require no CLI.
