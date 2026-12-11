# Network Interface Health Monitor

Python tool for network engineers to evaluate interface health from read-only counter snapshots. It models IF-MIB-style data and includes an optional local Linux interface collector.

## Try the mock lab

Python 3.11+; no extra packages, devices, credentials or cloud account.
```shell
python monitor.py --demo
python monitor.py --demo --format json --output report.json
python -m unittest discover -s tests -v
```

Demo: mock core switch 192.0.2.11 has a 1-Gbps port running at 90% inbound utilization, 2 input errors/s and 15 output discards/s; mock edge router 192.0.2.12 has an admin-up/oper-down link. These are documentation IP addresses. examples/build_mock.py contains the populated variables.

## Monitoring design

- Use two timestamped samples, keyed by device and ifIndex; counters are cumulative, so a single large value is not a rate.
- Calculate directional bit/s = octet delta * 8 / elapsed seconds. Utilization percent = bit/s / interface speed * 100. Do not sum full-duplex RX/TX utilization.
- Calculate error and discard deltas per second independently. Errors are not necessarily CRCs, and discards are not proof of congestion.
- Detect administrative and operational state, observed state changes, missing interfaces, counter decreases, boot/discontinuity changes, speed changes and sample gaps. Do not invent rates across resets or wraps.
- Default warning thresholds: 80% utilization, 1 error/s, 10 discards/s, max interval 300s. Adjust --utilization, --errors, --discards, --max-gap based on approved baseline.

## External telemetry and polling

Use an authorized SNMPv3 authPriv or read-only telemetry collector to export an array of snapshots in examples/snapshots.json shape. Normalize IF-MIB ifHCInOctets/ifHCOutOctets, ifInErrors/ifOutErrors and ifInDiscards/ifOutDiscards; convert ifHighSpeed Mbit/s to bit/s, and preserve ifCounterDiscontinuityTime and a collector boot identifier. Do not use legacy 32-bit octet counters for fast interfaces. No SNMP socket client is included.

```shell
python monitor.py --input examples/snapshots.json
python monitor.py --watch telemetry.json --iterations 60 --poll-seconds 10
```

Watch mode reads the latest pair from a collector-owned array, checks current timestamps and does not repeat an unchanged sample. Have the collector atomically replace the file with fresh samples. Historical fixtures are intentionally stale in watch mode; replay with --demo or --input instead. A missed collection is UNKNOWN, not a healthy state.

## Optional local Linux live collector

On an authorized Linux host, select actual local interfaces; the following uses a mock interface name to demonstrate the CLI.
```shell
python collect_linux.py --interface eth0 --device atlas-linux-lab --interval 10 --samples 3 --output linux-samples.json
python monitor.py --input linux-samples.json
```

This reads only /sys/class/net statistics and the boot identifier. Linux rx_dropped/tx_dropped semantics are not identical to every vendor's IF-MIB counters. Linux does not supply IF-MIB discontinuity time here, so a reset that catches up above the old value may be invisible. Speed can be unknown for virtual links. No live Linux collector was run; tests use fake sysfs files on Windows.

## Output

Each interval includes per-interface findings, rates and aggregate counts. Exit 0 no WARN/CRITICAL/UNKNOWN, 1 warning/critical, 2 unknown/error. A JSON output contains an array of interval reports; screen JSON mode emits each report separately. WARN indicates investigation, not confirmed root cause. Link transitions are observed changes, not exact flap counts. Use longer sampling or device event logs for flap frequency.

## References

- [RFC 2863 IF-MIB](https://datatracker.ietf.org/doc/rfc2863/)
- [Linux interface statistics](https://docs.kernel.org/networking/statistics.html)

Local tests: 12 passed. Offline demo and JSON output verified; no network equipment was queried.
