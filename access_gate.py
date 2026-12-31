"""Access verification for the container deployment. Missing config denies all."""
import json
import re
from pathlib import Path

import jwt

HOST = "mmo.kynangso.com"


class AccessGate:
    def __init__(self, path=Path("/run/hive/access.json")):
        self.keys = None
        if not path.exists():
            return
        cfg = json.loads(path.read_text())
        team = cfg["team"]
        if not re.fullmatch(r"[a-z0-9-]+", team):
            raise ValueError("Invalid team name")
        self.issuer = f"https://{team}.cloudflareaccess.com"
        self.aud = cfg["aud"]
        self.owner = cfg["email"].strip().casefold()
        if not self.owner or not self.aud:
            raise ValueError("Empty access settings")
        self.keys = jwt.PyJWKClient(self.issuer + "/cdn-cgi/access/certs", timeout=5)

    def allows(self, headers, method):
        if self.keys is None or headers.get("Host") != HOST:
            return False
        if method == "POST" and headers.get("Origin") != "https://" + HOST:
            return False
        token = headers.get("Cf-Access-Jwt-Assertion", "")
        if not token or len(token) > 16384:
            return False
        try:
            key = self.keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(token, key.key, algorithms=["RS256"],
                                issuer=self.issuer, audience=self.aud,
                                options={"require": ["exp", "iat", "email", "sub"]})
            return claims["email"].casefold() == self.owner
        except (jwt.PyJWTError, ValueError, TypeError, AttributeError, OSError):
            return False
