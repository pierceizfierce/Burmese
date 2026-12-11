"""Learning example: collect credentials without displaying them."""

import getpass

host = input("Enter lab host: ").strip()
username = input("Enter username: ").strip()
getpass.getpass("Password (not stored or printed): ")
print(f"Input collected for {username} at {host}.")
