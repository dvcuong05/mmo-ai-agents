#!/usr/bin/env python3
"""Run interactively as root, never pass secrets in argv."""
import getpass
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def write_private(path, content, group):
    tmp = Path(path + ".new")
    tmp.write_text(content)
    os.chown(tmp, 0, group)
    tmp.chmod(0o440)
    tmp.replace(path)


def main():
    if os.geteuid() or not sys.stdin.isatty():
        sys.exit("Run from an interactive root terminal.")
    os.chdir("/opt/hive-mmo")
    os.umask(0o077)
    team = input("Team name (without .cloudflareaccess.com): ").strip().lower()
    email = input("Allowed Google email: ").strip().lower()
    aud = input("Application Audience (AUD) tag: ").strip()
    if not (re.fullmatch(r"[a-z0-9-]+", team) and re.fullmatch(r"[^@\s]+@[^@\s]+", email)
            and re.fullmatch(r"[a-zA-Z0-9_-]{20,256}", aud)):
        sys.exit("Invalid team, email or AUD. No changes.")
    token = getpass.getpass("Tunnel token only (hidden): ").strip()
    if not re.fullmatch(r"[a-zA-Z0-9_+/=-]{80,4096}", token):
        sys.exit("Invalid token format. No changes.")
    compose = ["docker", "compose", "--profile", "edge"]
    subprocess.run(compose + ["stop", "tunnel"], check=True)
    write_private("config/access.json", json.dumps(dict(team=team, email=email, aud=aud)), 21787)
    write_private("secrets/token", token, 21788)
    subprocess.run(compose + ["restart", "hive"], check=True)
    subprocess.run(compose + ["up", "-d", "--no-build", "--force-recreate",
                              "--no-deps", "tunnel"], check=True)
    subprocess.run(compose + ["ps"], check=True)


if __name__ == "__main__":
    main()
