# SSH to Multiple Devices from devices file
from netmiko import ConnectHandler

with open("../source_lists/devices.txt") as routers:
    for IP in routers:
        Router = {
            "device_type": "cisco_ios",
            "ip": IP,
            "username": "roger",
            "password": __import__("os").environ[
                "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_SSH_TO_MULTIPLE_ROUTERS_PY_PASSWORD_10"
            ],
        }

        net_connect = ConnectHandler(**Router, ssh_strict=True, system_host_keys=True)

        print("Connecting to " + IP)
        print("-" * 79)
        output = net_connect.send_command("sh ip int brief")
        print(output)
        print()
        print("-" * 79)

# Finally close the connection
net_connect.disconnect()
