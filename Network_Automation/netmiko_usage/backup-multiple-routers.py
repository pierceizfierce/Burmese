import os
from pathlib import Path
# SSH to Multiple Devices from devices file
from netmiko import ConnectHandler

with open("../source_lists/devices.txt") as routers:
    for IP in routers:
        Router = {
            "device_type": "cisco_ios",
            "ip": IP,
            "username": os.environ["NETWORK_USERNAME"],
            "password": __import__("os").environ[
                "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_BACKUP_MULTIPLE_ROUTERS_PY_PASSWORD_10"
            ],
        }

        net_connect = ConnectHandler(**Router, ssh_strict=True, system_host_keys=True)

        hostname = net_connect.send_command("show run | i host")
        hostname.split(" ")
        hostname, device = hostname.split(" ")
        print("Backing up " + device)

        filename = (
            str(Path(os.environ["NETWORK_BACKUP_DIR"]) / (Path(device).name + ".txt"))
        )
        # to save backup to same folder as script use below line and comment out above line
        # filename = device + '.txt'

        showrun = net_connect.send_command("show run")
        showvlan = net_connect.send_command("show vlan")
        showver = net_connect.send_command("show ver")
        log_file = open(filename, "a")  # in append mode
        log_file.write(showrun)
        log_file.write("\n")
        log_file.write(showvlan)
        log_file.write("\n")
        log_file.write(showver)
        log_file.write("\n")

# Finally close the connection
net_connect.disconnect()
