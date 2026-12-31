"""Run inside the image with no network. Synthetic keys, no customer secrets."""
import json
import tempfile
import time
from pathlib import Path
from unittest.mock import Mock

from cryptography.hazmat.primitives.asymmetric import rsa
import jwt
from access_gate import AccessGate, HOST

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/"access.json"
    assert not AccessGate(path).allows({}, "GET")
    path.write_text(json.dumps(dict(team="example", aud="test", email="owner@example.org")))
    gate = AccessGate(path)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    gate.keys = Mock()
    gate.keys.get_signing_key_from_jwt.return_value.key = key.public_key()
    now = int(time.time())
    claims = dict(iat=now, exp=now+60, iss=gate.issuer, aud="test",
                  email="owner@example.org", sub="123")
    headers = {"Host": HOST, "Origin": "https://"+HOST}
    assert not gate.allows(headers, "GET")
    for changes in ({}, dict(aud="other"), dict(email="other@example.org"),
                    dict(iss="https://other.invalid"), dict(exp=now-1)):
        headers["Cf-Access-Jwt-Assertion"] = jwt.encode(claims | changes, key, algorithm="RS256")
        assert gate.allows(headers, "GET") == (not changes)
        assert gate.allows(headers, "POST") == (not changes)
        assert not gate.allows(headers | {"Origin": "https://other.invalid"}, "POST")
        assert not gate.allows(headers | {"Host": "other.invalid"}, "GET")
    print("Access gate tests passed")
