# Historical learning examples and security boundaries

The earlier learning and network device scripts are retained for study, not a
production-ready deployment system. The Telnet demonstrations are intentionally
disabled, and the legacy live-changing SSH examples require explicit operator
review and opt-in. SSH host keys must be known before connecting. The inventory
patching example now renders a local CSV-based maintenance plan; it does not
perform remote upgrades or store spreadsheet passwords.

The old examples may use private lab address ranges. Never assume an address,
host identifier, inventory, or credential is appropriate for your environment.
Review historical addresses and use approved lab targets only. Do not run against
a production network without change approval, testing, and rollback.

## Optional dependencies for historical examples

Install only the packages needed by the script in a separate virtual environment:
- Paramiko, Netmiko, NAPALM for SSH/network device examples.
- PyWinRM and pandas for historical Windows/inventory examples.
- boto3 for AWS examples.
- pyserial and pexpect for serial/interactive educational examples.

These legacy optional integrations were not live-tested and their complete
version compatibility is not certified. Modern documented projects have their
own requirements and offline test suites. Prefer those scoped dependencies.

## Legacy local-path hardening

The backup examples use NETWORK_USERNAME and NETWORK_BACKUP_DIR; the single-router
example additionally uses NETWORK_DEVICE_HOST. Create a protected local backup
directory before running; running configurations may contain sensitive material
and must never be committed or uploaded. The historical configuration examples
require NETWORK_DEVICE_1_HOST through NETWORK_DEVICE_6_HOST and their explicit
NETWORK_CONFIG_FILE or NETWORK_CORE_CONFIG_FILE / NETWORK_ACCESS_CONFIG_FILE
inputs. The media search example uses MEDIA_SEARCH_DIRECTORY. These variables
are deliberately not populated by the repository.
