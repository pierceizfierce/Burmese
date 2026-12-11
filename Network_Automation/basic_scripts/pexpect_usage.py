# Historical plaintext protocol demonstration: intentionally disabled.
# Telnet exposes credentials and traffic; use verified SSH instead.
raise SystemExit("Historical Telnet demo disabled; use SSH.")

# You can use the pexpect library to automate console interactions,
#   specially when dealing with devices that require interactive input.

# Example using pexpect:
import pexpect

switch = pexpect.spawn("telnet switch_ip")
switch.expect("Username:")
switch.sendline(__import__("os").environ["LAB_DEVICE_USERNAME"])
switch.expect("Password:")
switch.sendline(__import__("os").environ["LAB_DEVICE_PASSWORD"])
switch.expect("Switch>")
switch.sendline("show interfaces")
switch.expect("Switch>")
print(switch.before)

switch.close()
