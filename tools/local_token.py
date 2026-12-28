"""Mint explicitly local demo bearer tokens; never use in OIDC deployments."""
import argparse
import os
from datetime import UTC, datetime, timedelta

import jwt

p = argparse.ArgumentParser()
p.add_argument("subject")
p.add_argument("roles", nargs="+", choices=["developer", "reviewer", "applicant"])
args = p.parse_args()
secret = os.environ.get("GOVFLOW_LOCAL_SECRET", "")
if os.getenv("GOVFLOW_AUTH_MODE") != "local" or len(secret) < 32 or secret.startswith("replace-with"):
    raise SystemExit("Configure explicit local auth and a strong local secret.")
print(jwt.encode({"sub": args.subject, "roles": args.roles, "iss": "govflow-local",
                  "aud": "govflow-local-api", "exp": datetime.now(UTC) + timedelta(hours=1)},
                 secret, algorithm="HS256"))
