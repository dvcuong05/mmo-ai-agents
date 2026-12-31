#!/usr/bin/python3
"""Install the dedicated tunnel token or manage the owner via SSH."""
import getpass
import os
import re
import subprocess
import sys
import warnings
from pathlib import Path


def main():
    if os.geteuid() or not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit("Run in an interactive root terminal.")
    os.chdir(Path(__file__).resolve().parent)
    os.umask(0o077)
    warnings.simplefilter("error", getpass.GetPassWarning)
    compose = ["docker", "compose", "--profile", "edge"]
    args = sys.argv[1:]
    if args in (["setup"], ["reset"], ["history"]):
        subprocess.run(compose + ["exec", "hive", "python", "auth.py", *args], check=True)
        return
    if args != ["tunnel"]:
        sys.exit("Usage: ./activate tunnel | setup | reset | history")
    token = getpass.getpass("Cloudflare Tunnel token only (hidden): ").strip()
    if not re.fullmatch(r"[a-zA-Z0-9_+/=-]{80,4096}", token):
        sys.exit("Invalid token format. No changes.")
    tmp = Path("secrets/token.new")
    tmp.write_text(token)
    os.chown(tmp, 0, 21788)
    tmp.chmod(0o440)
    tmp.replace("secrets/token")
    subprocess.run(compose + ["up", "-d", "--no-build", "--force-recreate",
                              "--no-deps", "tunnel"], check=True)
    subprocess.run(compose + ["ps"], check=True)


if __name__ == "__main__":
    main()
