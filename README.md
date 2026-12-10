# Burmese | Python Network & Infrastructure Automation

## Native Cloud and Kubernetes Automation — Batches 1–6

See the [native automation project catalog](./kubernetes-native) for the new provider/API-backed
automation, including security documentation, scoped permissions, mock tests, and
operator-controlled execution. No infrastructure is deployed automatically.

## Cloud Network Engineering Lab Catalog

Explore [60 new cloud network engineering labs](./cloud-network-labs), organized by
routing, security, operations, hybrid connectivity, AWS, Azure, and GCP.

Each lab has documented thresholds, synthetic pass/fail evidence, and a local
validation workflow. These are offline training exercises; they do not collect
live cloud telemetry or deploy resources. Existing featured projects and learning
examples remain available below.

A collection of Python projects, diagnostic tools, and automation
scripts demonstrating network engineering, cloud connectivity,
infrastructure management, network security, and operational troubleshooting.

The repository covers AWS, Azure, Google Cloud, Kubernetes, Cisco,
enterprise networking, and hybrid infrastructure environments.

It includes both foundational Python exercises and advanced
engineering projects.

## Featured Network Engineering Projects

| Project | Description |
|---|---|
| [Network Root Cause Analysis](./python-network-root-cause-analysis) | Correlates network diagnostic observations to identify potential connectivity issues. |
| [Hybrid DNS Diagnostics](./python-hybrid-dns-diagnostics) | Troubleshoots DNS resolution across hybrid network environments. |
| [Cloud Load Balancer Diagnostics](./cloud-load-balancer-diagnostics) | Analyzes cloud load balancer configuration and potential connectivity issues. |
| [Azure Hybrid Path Analyzer](./Network_Automation/azure-hybrid-path-analyzer) | Evaluates network connectivity paths and potential routing or security issues in hybrid Azure environments. |
| [GCP Network Connectivity Analyzer](./Network_Automation/gcp-network-connectivity-analyzer) | Analyzes Google Cloud network connectivity and potential traffic path issues. |
| [GCP Network Auditor](./Network_Automation/gcp-network-auditor) | Audits Google Cloud network configuration and potential security risks. |
| [Kubernetes Network Diagnostics](./Network_Automation/kubernetes-network-diagnostics) | Examines Kubernetes network health, service endpoints, DNS readiness, and network policies. |
| [Kubernetes Network Policy Lab](./kubernetes-network-policy-lab) | Demonstrates Kubernetes network isolation and security policy concepts. |
| [Cisco FMC REST API Automation](./cisco-fmc-rest-api-automation) | Demonstrates firewall policy auditing through Cisco Firepower Management Center REST APIs. |

## Cloud Infrastructure Automation

The [Cloud Automation](./Cloud_Automation) directory contains Python
scripts exploring virtual infrastructure provisioning and AWS services.

| Script | Description |
|---|---|
| [Virtual Machine Creation](./Cloud_Automation/VM_Creation.py) | Virtual machine provisioning automation. |
| [AWS Infrastructure Formation](./Cloud_Automation/aws_formation.py) | AWS infrastructure provisioning examples. |
| [AWS EC2 Formation](./Cloud_Automation/aws_EC2_formation_v2.py) | EC2 instance provisioning automation. |
| [AWS Elastic Load Balancing](./Cloud_Automation/aws_ELB_formation.py) | AWS load balancer provisioning examples. |
| [AWS Route 53](./Cloud_Automation/aws_Route53zone_formation.py) | DNS hosted zone automation. |
| [AWS S3](./Cloud_Automation/aws_s3_formation.py) | S3 storage provisioning examples. |
| [AWS Auto Scaling](./Cloud_Automation/basic_auto_scaling_config.py) | Basic auto scaling configuration. |
| [AWS EBS](./Cloud_Automation/ebs_config.py) | Elastic Block Store configuration automation. |

## Enterprise Network Automation

The [Network Automation](./Network_Automation) directory contains
scripts demonstrating programmatic network device management,
configuration collection, and connectivity troubleshooting.

### Netmiko Automation

[View Netmiko scripts](./Network_Automation/netmiko_usage)

- Single-device and multi-device SSH connectivity
- Router configuration backups
- Multi-router configuration backups
- Network device configuration management
- Device type handling
- Configuration saving
- Multiple Netmiko implementation examples

### NAPALM Automation

[View NAPALM scripts](./Network_Automation/napalm_usage)

- Programmatic network device interaction
- Network automation using vendor abstraction
- Multiple NAPALM implementation examples

### Python and Ansible Integration

[View Ansible integration scripts](./Network_Automation/ansible_python)

- Executing Ansible through Python
- Invoking network configuration playbooks
- Integrating Python with configuration management workflows

### Connectivity and Device Troubleshooting

| Project | Description |
|---|---|
| [Basic Network Scripts](./Network_Automation/basic_scripts) | Foundational network automation and device interaction examples. |
| [Port Connectivity Check](./Network_Automation/basic_scripts/check_port.py) | Network port connectivity testing. |
| [SSH Device Connectivity](./Network_Automation/basic_scripts/SSH%20Into%20device%20%28SW%29.py) | SSH-based network device interaction. |
| [Serial Connectivity](./Network_Automation/basic_scripts/Serial_into_device.py) | Serial connection automation. |
| [Pexpect Automation](./Network_Automation/basic_scripts/pexpect_usage.py) | Interactive command automation. |
| [Ping Diagnostics](./Network_Automation/subprocess/ping.py) | Programmatic connectivity testing. |
| [Ping and Traceroute](./Network_Automation/subprocess/ping-trace.py) | Network reachability and traffic path diagnostics. |

## Certificate and Domain Validation

[View Domain Control Validation scripts](./Network_Automation/DomainControlValidation)

- Domain control validation examples
- Certificate-related validation workflows
- Certificate and non-certificate script variations

## System Administration and Patch Management

[View server maintenance scripts](./Server_Updates_and_Patching)

| Script | Description |
|---|---|
| [Server Updates and Patching](./Server_Updates_and_Patching/ServerUpdatesandPatching.py) | Server update and maintenance automation. |
| [Multi-Server Updates and Patching](./Server_Updates_and_Patching/MultiServerUpdateandPatching.py) | Update and maintenance automation across multiple servers. |

## System Monitoring

[View system monitoring scripts](./System_Monitoing)

- Software and system monitoring examples
- Multiple monitoring script implementations
- Python-based operational monitoring

## Additional Python Projects

| Project | Description |
|---|---|
| [Ecommerce Utilities](./Side_Projects/Ecommerce) | Shipping and ecommerce-related programming examples. |
| [Media Organizer](./Side_Projects/MediaOrganizer) | File discovery, organization, and automated media file renaming. |

## Python Fundamentals

The [Lessons](./Lessons) directory contains foundational programming
exercises demonstrating:

- Variables and expressions
- Arithmetic and logical operators
- Conditional statements
- For and while loops
- Lists, tuples, and dictionaries
- Functions and arguments
- Classes and constructors
- Object-oriented programming
- Inheritance
- Exception handling
- Python modules and packages
- File and directory operations
- Reusable functions
- User input and basic application development

These exercises document the progression from foundational Python
programming to more advanced infrastructure and network automation.

## Technical Skills Demonstrated

### Network Engineering

- Network connectivity troubleshooting
- Routing and traffic path analysis
- Hybrid cloud connectivity
- DNS diagnostics
- Load balancer diagnostics
- Network configuration management
- Root cause analysis
- Network device automation
- Multi-vendor networking

### Cloud and Infrastructure

- AWS infrastructure automation
- Microsoft Azure networking
- Google Cloud networking
- Kubernetes networking
- Hybrid infrastructure
- Virtual machine provisioning
- Server maintenance and patching

### Network Security

- Firewall policy auditing
- Network segmentation
- Kubernetes network policies
- Certificate and domain validation
- Configuration security analysis
- Read-only diagnostic workflows
- Least-privilege access principles

### Software and Automation Engineering

- Python
- REST API integration
- JSON processing
- Netmiko
- NAPALM
- Ansible integration
- SSH automation
- Boto3 and cloud automation concepts
- Error and exception handling
- Structured reporting
- Modular programming
- Automated unit testing
- Git and version control

## Security Practices

Security considerations demonstrated across the repository include:

- Separation of credentials from source code
- Environment-based credential management
- Exclusion of sensitive local files through .gitignore
- Use of mock data and illustrative network addresses
- Read-only API access for diagnostic and auditing workflows
- Least-privilege access principles
- Human-reviewed infrastructure changes

Older learning examples should be reviewed before use in
any operational environment.

## Testing and Documentation

Featured projects include, where applicable:

- Detailed project documentation
- Commented Python source code
- Mock network environments
- Example configuration files
- Python unit tests
- Structured diagnostic reports
- Security documentation
- Error handling
- Technical walkthroughs

## Getting Started

Each featured project contains its own README describing its
requirements, configuration, dependencies, and execution procedures.

Review the relevant documentation before running any script.

Use isolated lab environments and mock data whenever possible.
Do not execute provisioning or configuration-changing scripts
against production infrastructure without appropriate review
and authorization.

## Disclaimer

This repository contains personal lab projects, educational exercises,
and technical demonstrations developed to explore Python programming,
network engineering, infrastructure automation, and security.

These examples are not represented as validated production deployments.

## License

See [LICENSE.md](./LICENSE.md) for licensing information.

## Automated testing

See [GitHub Actions CI](./CI.md) for the offline validation workflow, local test commands and security scope.


## Native Azure and GCP diagnostics

See [cloud-native](./cloud-native/) for CLI-backed route, NSG and VPN diagnostics.
