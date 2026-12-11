from netmiko import ConnectHandler

# First create the device object using a dictionary
CSR = {
    "device_type": "cisco_ios",
    "ip": "192.168.1.220",
    "username": "roger",
    "password": __import__("os").environ[
        "LAB_NETWORK_AUTOMATION_NETMIKO_USAGE_SSH_TO_ROUTER_PY_PASSWORD_8"
    ],
}

# Next establish the SSH connection
net_connect = ConnectHandler(**CSR, ssh_strict=True, system_host_keys=True)

# Then send the command and print the output
output = net_connect.send_command("show ip int brief")
print(output)

# Finally close the connection
net_connect.disconnect()
