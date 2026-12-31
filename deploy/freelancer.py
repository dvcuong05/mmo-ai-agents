#!/usr/bin/python3 -I
"""Private SSH connector. Only authenticated operation: GET current user."""
import argparse
import getpass
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import warnings

BASE = Path(__file__).resolve().parent
CRED = BASE / "secrets" / "freelancer.cred"


def credentials(value, encrypt=False):
    command = ["/usr/bin/systemd-creds", "--name=hive-freelancer"]
    command += ["--with-key=host", "encrypt"] if encrypt else ["decrypt"]
    return subprocess.run(command + ["-", "-"], input=value, check=True,
                          stdout=subprocess.PIPE, timeout=15).stdout


def profile(token):
    if not re.fullmatch(r"[!-~]{10,4096}", token):
        raise ValueError("Invalid token format")
    client = http.client.HTTPSConnection("www.freelancer.com", timeout=12)
    try:
        client.request("GET", "/api/users/0.1/self/?jobs=true",
                       headers={"freelancer-oauth-v1": token, "Accept": "application/json"})
        response = client.getresponse()
        if response.status != 200:
            sys.exit(f"Freelancer HTTP {response.status}. Check Live token, permissions and expiry.")
        result = json.loads(response.read(1000000))["result"]
        if not result.get("id"):
            raise ValueError("Missing user")
        name = re.sub(r"[^a-zA-Z0-9_.-]", "", str(result.get("username") or result["id"]))
        skills = [job["name"] for job in result.get("jobs") or [] if isinstance(job, dict) and job.get("name")]
        return name, skills
    finally:
        client.close()


def store(token):
    encrypted = credentials(token.encode("ascii"), True)
    if credentials(encrypted) != token.encode("ascii"):
        sys.exit("Credential verification failed. Nothing saved.")
    CRED.parent.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CRED.parent, delete=False) as f:
        f.write(encrypted)
    os.replace(f.name, CRED)


def matches(skills):
    # Use the same public project selection as HIVE. No token is sent to this feed.
    sys.path.insert(0, str(BASE))
    import engine
    import pipeline
    pipeline.discover(engine.fetch)
    with engine.connect(":memory:") as db:
        projects = pipeline.opportunities(pipeline.memory(db))
    terms = " ".join(skills).lower()
    def relevant(p):
        words = {"clean": ("excel", "data entry", "data processing", "data cleansing"),
                 "convert": ("json", "python", "data processing"),
                 "reconcile": ("excel", "accounting", "data analysis", "data processing")}
        return any(x in terms for x in words[p["kind"]])
    for p in sorted(projects, key=relevant, reverse=True)[:10]:
        print("Skill match" if relevant(p) else "Review", p["budget"], p["url"])
    if not projects:
        print("No matching projects right now.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["connect", "status", "match", "disconnect"])
    args = parser.parse_args()
    if os.geteuid() or not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit("Use an interactive root SSH terminal.")
    os.umask(0o077)
    warnings.simplefilter("error", getpass.GetPassWarning)
    if args.action == "disconnect":
        CRED.unlink(missing_ok=True)
        print("Removed from HIVE. Also revoke the token on Freelancer.")
        return
    if args.action == "connect":
        token = getpass.getpass("Freelancer LIVE personal access token (hidden): ").strip()
    elif CRED.exists():
        token = credentials(CRED.read_bytes()).decode("ascii")
    else:
        sys.exit("Not connected. Run freelancer connect first.")
    name, skills = profile(token)
    print(f"Freelancer account: {name} | {len(skills)} skills")
    if args.action == "connect":
        if input("Save encrypted credential for this account? [y/N] ").strip().lower() != "y":
            sys.exit("Cancelled. Nothing saved.")
        store(token)
        print("Connected. Run freelancer match to see projects.")
    elif args.action == "match":
        matches(skills)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, AttributeError, TypeError, OSError, subprocess.SubprocessError,
            http.client.HTTPException, getpass.GetPassWarning):
        sys.exit("Connection or credential error. Check Live access and systemd-creds.")
