import os
from netmiko import ConnectHandler

# define switches to configure
iosv0_l2 = {
    "device_type": "cisco_ios",
    "ip": "10.0.0.100",
    "username": "pierce",
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_9"
    ],  # DO NOT HARDCODE PASSWORDS
}

iosv1_l2 = {
    "device_type": "cisco_ios",
    "ip": "10.0.0.101",
    "username": "pierce",
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_16"
    ],  # DO NOT HARDCODE PASSWORDS
}

iosv2_l2 = {
    "device_type": "cisco_ios",
    "ip": "10.0.0.102",
    "username": "pierce",
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_23"
    ],  # DO NOT HARDCODE PASSWORDS
}

iosv3_l2 = {
    "device_type": "cisco_ios",
    "ip": "10.0.0.103",
    "username": "pierce",
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_30"
    ],  # DO NOT HARDCODE PASSWORDS
}
iosv4_l2 = {
    "device_type": "cisco_ios",
    "ip": "10.0.0.104",
    "username": "pierce",
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_36"
    ],  # DO NOT HARDCODE PASSWORDS
}
iosv5_l2 = {
    "device_type": "cisco_ios",
    "ip": "10.0.0.105",
    "username": "pierce",
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_42"
    ],  # DO NOT HARDCODE PASSWORDS
}

# define files to read
sw_config = os.path.dirname(os.path.abspath(__file__))
filename = os.path.join(
    sw_config,
    r"C:\Users\dpierce\PycharmProjects\Burmese\Network_Automation\source_lists\iosv_l2_cisco_access_switch_design.txt",
)

with open(filename) as f:
    lines = f.read().splitlines()
print(lines)

# define targets
all_devices = [iosv0_l2, iosv1_l2, iosv2_l2, iosv3_l2, iosv4_l2, iosv5_l2]

for devices in all_devices:
    net_connect = ConnectHandler(**devices)
    output = net_connect.send_config_set(lines)
    print(output)
