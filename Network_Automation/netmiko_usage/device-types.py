# Simple script to show all the device types available with Netmiko

from netmiko import ConnectHandler

# Just pick an 'invalid' device_type
cisco1 = {
    "device_type": "invalid",
    "host": "cisco1.lasthop.io",
    "username": "pyclass",
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_DEVICE_TYPES_PY_PASSWORD_10"
    ],
}

net_connect = ConnectHandler(**cisco1, ssh_strict=True, system_host_keys=True)
net_connect.disconnect()
