# Code walkthrough

1. collect_aws() uses the SDK paginator for listeners and groups, then DescribeTargetHealth for each target group. Per-group errors remain incomplete evidence.
2. diagnose() compares expected listener ports, interprets AWS health states and maps selected reason codes to targeted next checks.
3. Azure uses exported DipAvailability series. The exact five dimensions identify a backend/port/front-end/protocol combination; aggregated data is not equivalent.
4. A timestamp and metric range check prevent stale or invalid samples from becoming healthy.
5. main() chooses offline or explicitly scoped live AWS mode, exports sanitized findings, and returns 2 for unknown evidence.

## Example investigation
An HTTPS listener exists, but target 10.50.1.12 has Target.Timeout. Compare the health check path/port with the application listener, verify SGs, route tables and backend logs, then retest. For the Azure 0% probe sample, inspect NSG probe traffic, configured protocol and actual service. Do not deregister or reset a backend automatically.
