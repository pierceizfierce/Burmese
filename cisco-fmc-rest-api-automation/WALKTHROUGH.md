# Code walkthrough

1. authority() restricts the manager to an HTTPS authority and collect() requires explicit domain and ACP UUID.
2. Authentication POST exchanges credentials for an access token. The password is prompted; neither token nor raw response is printed.
3. page_list() requests expanded resources with offset and limit, rebuilds same-origin URLs, detects duplicate items, rejects partial/stalled pagination and bounds the loop.
4. audit() distinguishes disabled/deny rules, broad allow/trust candidates and unresolved object references. Unresolved objects never become an assumed any-source.
5. Inventory counts hosts/networks/groups; missing permissions remain UNKNOWN. Reports contain fixed findings and rule indices.

## Example investigation
Inspect the wide allow candidate's exact position, zone constraints, objects, applications, IPS policy, default action and logging. Correlate an FTD connection event with the deployed ACP revision before proposing a correction. FMC policy edits and FTD deployment are separate change steps; neither is automated.
