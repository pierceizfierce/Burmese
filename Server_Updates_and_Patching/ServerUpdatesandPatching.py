# Historical live-changing example. Review commands, verify target and obtain approval before execution.
import os

if os.environ.get("ALLOW_LEGACY_LIVE_CHANGES") != "I_HAVE_REVIEWED_THE_TARGET":
    raise SystemExit("Live-changing legacy example blocked; review before enabling.")

import paramiko
import winrm
import pandas as pd

ssh = paramiko.SSHClient()
ssh.load_system_host_keys()
ssh.set_missing_host_key_policy(paramiko.RejectPolicy())
ssh.connect(
    "linux_server_ip",
    username="your_username",
    password=__import__("os").environ[
        "LAB_SERVER_UPDATES_AND_PATCHING_SERVERUPDATESANDPATCHING_PY_PASSWORD_7"
    ],
)

stdin, stdout, stderr = ssh.exec_command("sudo apt update && sudo apt upgrade -y")
print(stdout.read().decode())
ssh.close()

session = winrm.Session(
    "windows_server_ip",
    auth=("your_username", __import__("os").environ["LAB_WINRM_PASSWORD"]),
)
encoded_ps = (
    f"[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.SecurityProtocolType]::Tls12; "
    f"Invoke-Expression (New-Object System.Net.WebClient).DownloadString("
    f"'https://chocolatey.org/install.ps1'); choco upgrade all -y "
)

result = session.run_ps(encoded_ps)
print(result.std_out.decode())
