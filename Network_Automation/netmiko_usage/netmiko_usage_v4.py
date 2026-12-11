import os
from netmiko import ConnectHandler

# This historical example sends configuration commands; require explicit review.
if os.environ.get("ALLOW_LEGACY_LIVE_CHANGES") != "I_HAVE_REVIEWED_THE_TARGET":
    raise SystemExit("Legacy configuration example disabled pending explicit review.")

# define switches to configure
iosv0_l2 = {
    "device_type": "cisco_ios",
    "ip": os.environ["NETWORK_DEVICE_1_HOST"],
    "username": os.environ["NETWORK_USERNAME"],
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_9"
    ],  # DO NOT HARDCODE PASSWORDS
}

iosv1_l2 = {
    "device_type": "cisco_ios",
    "ip": os.environ["NETWORK_DEVICE_2_HOST"],
    "username": os.environ["NETWORK_USERNAME"],
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_16"
    ],  # DO NOT HARDCODE PASSWORDS
}

iosv2_l2 = {
    "device_type": "cisco_ios",
    "ip": os.environ["NETWORK_DEVICE_3_HOST"],
    "username": os.environ["NETWORK_USERNAME"],
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_23"
    ],  # DO NOT HARDCODE PASSWORDS
}

iosv3_l2 = {
    "device_type": "cisco_ios",
    "ip": os.environ["NETWORK_DEVICE_4_HOST"],
    "username": os.environ["NETWORK_USERNAME"],
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_30"
    ],  # DO NOT HARDCODE PASSWORDS
}
iosv4_l2 = {
    "device_type": "cisco_ios",
    "ip": os.environ["NETWORK_DEVICE_5_HOST"],
    "username": os.environ["NETWORK_USERNAME"],
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_36"
    ],  # DO NOT HARDCODE PASSWORDS
}
iosv5_l2 = {
    "device_type": "cisco_ios",
    "ip": os.environ["NETWORK_DEVICE_6_HOST"],
    "username": os.environ["NETWORK_USERNAME"],
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_NETMIKO_USAGE_V4_PY_PASSWORD_42"
    ],  # DO NOT HARDCODE PASSWORDS
}

# define files to read
sw_config = os.path.dirname(os.path.abspath(__file__))
filename = os.path.join(
    sw_config,
    os.environ["NETWORK_CONFIG_FILE"],
)

with open(filename) as f:
    lines = f.read().splitlines()
print(lines)

# define targets
all_devices = [iosv0_l2, iosv1_l2, iosv2_l2, iosv3_l2, iosv4_l2, iosv5_l2]

for devices in all_devices:
    net_connect = ConnectHandler(**devices, ssh_strict=True, system_host_keys=True)
    output = net_connect.send_config_set(lines)
    print(output)
