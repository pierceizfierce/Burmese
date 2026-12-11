"""Optional read-only Linux sysfs collector for approved local interfaces."""
import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

COUNTER_FILES={"in_octets":"rx_bytes","out_octets":"tx_bytes",
               "in_errors":"rx_errors","out_errors":"tx_errors",
               "in_discards":"rx_dropped","out_discards":"tx_dropped"}


def collect(names,device,root=Path("/sys/class/net"),boot=Path("/proc/sys/kernel/random/boot_id")):
    # Read kernel-provided statistics only. No sudo, sockets or device commands.
    boot_id=boot.read_text().strip()
    rows=[]
    for name in names:
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,15}",name) or name in (".",".."):
            raise ValueError("Invalid interface name")
        iface=root/name
        if not iface.is_dir():
            raise ValueError("Interface unavailable")
        def read(field): return (iface/field).read_text().strip()
        def counter(field):
            try:
                value=int(read("statistics/"+field))
                return value if value>=0 else None
            except (OSError,ValueError):
                return None
        try:
            speed=max(0,int(read("speed")))*1_000_000  # sysfs speed is Mbit/s
        except (OSError,ValueError):
            speed=0
        oper=read("operstate").replace("lowerlayerdown","lower_layer_down").replace("notpresent","not_present")
        rows.append(dict(device=device,ifindex=int(read("ifindex")),name=name,
                         speed_bps=speed,admin="up" if int(read("flags"),16)&1 else "down",
                         oper=oper,boot_id=boot_id,
                         # Linux does not expose the IF-MIB discontinuity timestamp.
                         discontinuity=None,counters={k:counter(v) for k,v in COUNTER_FILES.items()}))
    return dict(timestamp=datetime.now(timezone.utc).isoformat(),interfaces=rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--interface",action="append",required=True)
    p.add_argument("--device",default="atlas-linux-lab")
    p.add_argument("--interval",type=int,default=10)
    p.add_argument("--samples",type=int,default=2)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if not 1<=a.interval<=3600 or not 2<=a.samples<=1000 or len(set(a.interface))!=len(a.interface):
        p.error("Invalid interval, sample count or duplicate interface")
    try:
        samples=[]
        for i in range(a.samples):
            samples.append(collect(a.interface,a.device))
            if i+1<a.samples: time.sleep(a.interval)
        with a.output.open("x",encoding="utf-8") as f: json.dump(samples,f,indent=2)
        return 0
    except (OSError,ValueError):
        print("Unable to collect local Linux counters or write new output.",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
