# Azure Firewall Log Analyzer

Query structured AZFWNetworkRule logs in one explicit workspace for one firewall and previous hour. Aggregate total/denied counts per protocol; no raw IPs or messages. Requires diagnostic settings and approved workspace read permission. Live: --workspace (GUID) --firewall-id (ARM ID) --subscription (UUID). Empty logs do not imply healthy traffic. Log query may incur usage cost; no application or DNAT rule analysis.

From cloud-native run mock demo: `python -m azure_firewall_log_analyzer --fixture azure_firewall_log_analyzer/mock.json`. The live mode omits fixture and requires explicit approved scope. Run `python -B -m unittest -v`. Exit 1 indicates unfavorable/unknown evidence; 2 indicates invalid/API error.
