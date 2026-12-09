# Code walkthrough

1. config.json declares resolver addresses, exact names/record types and expected answers per query; expected sets can intentionally differ.
2. normalize() canonicalizes addresses and DNS names to compare record sets without case/order artifacts.
3. validate() rejects bad resolver addresses, duplicate IDs and excessive query scope before sending traffic.
4. live_reader() creates an independent resolver with configure=False and a bounded lifetime, preserving the caller-specified server and absolute name.
5. evaluate() differentiates DNS negative answers, transport/collection failure and answer mismatch, preserving CNAME evidence.

## Example investigation
The on-premises resolver returns the fictional public address while Azure returns the expected private address. Check conditional forwarder target, private-zone network link and DNS cache before changing records. AWS resolver timeout suggests checking both TCP/UDP 53 and the hybrid route; it is not proof of a firewall deny.
