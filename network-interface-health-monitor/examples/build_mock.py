"""Mock interface counters (IF-MIB-style values normalized to seconds and bps)."""
import copy
import json
from pathlib import Path

CORE_IP = "192.0.2.11"
EDGE_IP = "192.0.2.12"
SPEED_BPS = 1_000_000_000


def build():
    def row(device, ifindex, name):
        return dict(device=device, ifindex=ifindex, name=name, speed_bps=SPEED_BPS,
                    admin="up", oper="up", boot_id="mock-boot-1", discontinuity=0,
                    counters=dict(in_octets=100_000_000_000,out_octets=80_000_000_000,
                                  in_errors=10,out_errors=0,in_discards=0,out_discards=0))
    old = [row(CORE_IP,1,"GigabitEthernet1/0/1"),row(EDGE_IP,2,"GigabitEthernet0/0/0"),
           row(CORE_IP,3,"GigabitEthernet1/0/3")]
    new = copy.deepcopy(old)
    new[0]["counters"]["in_octets"] += 6_750_000_000  # 900 Mbps over 60s
    new[0]["counters"]["in_errors"] += 120
    new[0]["counters"]["out_discards"] += 900
    new[1]["oper"] = "down"
    new[2]["counters"]["in_octets"] += 75_000_000
    return [dict(timestamp="2026-12-09T12:00:00Z",interfaces=old),
            dict(timestamp="2026-12-09T12:01:00Z",interfaces=new)]


if __name__ == "__main__":
    (Path(__file__).parent/"snapshots.json").write_text(json.dumps(build(),indent=2)+"\n",encoding="utf-8")
