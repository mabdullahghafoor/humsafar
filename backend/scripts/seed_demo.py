"""Demo family for the pitch: Ali (Primary Guardian), Ammi (Dependent) and Sara (Secondary Guardian).

Built through the real API, so every rule runs (identity check, link, invite). Safe to run again: accounts that
already exist are reused. Nothing here is a real person; the e-mails use example.com.

Run from the backend folder:
    python scripts\\seed_demo.py                       (staging)
    python scripts\\seed_demo.py http://127.0.0.1:8000  (a local server)
"""

import json
import sys
import urllib.error
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://humsafar-api-s851.onrender.com").rstrip("/")
PASSWORD = "Demo-Humsafar-2026"  # demo accounts only
PHOTO = "VGhpcyBpcyBhIHBob3Rv"  # the mock identity check accepts any text here

ALI = {"email": "demo.ali@example.com", "phone": "03001110001", "full_name": "Ali Raza"}
AMMI = {"email": "demo.ammi@example.com", "phone": "03211110002", "full_name": "Ammi Zainab"}
SARA = {"email": "demo.sara@example.com", "phone": "03001110093", "full_name": "Sara Raza"}


def call(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:  # a sleeping free server can take a minute
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"raw": raw.decode(errors="replace")[:200]}


def stop(step, code, body):
    print(f"\nSTOPPED at: {step}  (status {code})\n{json.dumps(body)[:400]}")
    sys.exit(1)


def sign_in(who):
    return call("POST", "/auth/login", {"email": who["email"], "password": PASSWORD})


def register(who, role, invite_token=None):
    body = {**who, "password": PASSWORD, "role": role}
    if invite_token:
        body["invite_token"] = invite_token
    return call("POST", "/auth/register", body)


def main():
    print(f"Server: {BASE}")

    print("1. Ali (Primary Guardian)")
    code, r = sign_in(ALI)
    if code != 200:
        code, r = register(ALI, "guardian")
        print("   registered:", code)
        if code != 201:
            stop("register Ali", code, r)
        code, r = sign_in(ALI)
        if code != 200:
            stop("sign in Ali", code, r)
    ali_token = r["access_token"]
    code, r = call("POST", "/guardians/me/verify-cnic", {"cnic": "42101-1234567-1"}, ali_token)
    print("   identity check:", code, r.get("verified"))

    print("2. Ammi (Dependent)")
    code, r = sign_in(AMMI)
    if code == 200:
        dep = r["user"]["user_id"]
    else:
        code, r = register(AMMI, "dependent")
        print("   registered:", code)
        if code != 201:
            stop("register Ammi", code, r)
        dep = r["user_id"]
    code, r = call(
        "POST", f"/dependents/{dep}/kyc-verify",
        {"password": PASSWORD, "cnic": "42101-7654321-1", "liveness_image": PHOTO},
    )
    print("   identity check:", code, r.get("status"))

    print("3. Link Ammi to Ali")
    code, r = call("POST", f"/dependents/{dep}/link", token=ali_token)
    print("   link:", code, "(201 = new link; another code usually means it already exists)")

    print("4. Sara (Secondary Guardian)")
    code, r = sign_in(SARA)
    if code != 200:
        code, inv = call("POST", f"/dependents/{dep}/guardians/invite", {"phone": SARA["phone"]}, ali_token)
        print("   invite:", code)
        if code != 200:
            stop("invite Sara", code, inv)
        code, r = register(SARA, "guardian", invite_token=inv["invite_token"])
        print("   registered:", code)
        if code != 201:
            stop("register Sara", code, r)
        code, r = sign_in(SARA)
        if code != 200:
            stop("sign in Sara", code, r)
    sara_token = r["access_token"]
    code, r = call("POST", "/guardians/me/verify-cnic", {"cnic": "42101-2345678-1"}, sara_token)
    print("   identity check:", code, r.get("verified"))

    print("\nDONE. Demo accounts (password for all three: " + PASSWORD + ")")
    for who, role in ((ALI, "Primary Guardian"), (AMMI, "Dependent"), (SARA, "Secondary Guardian")):
        print(f"  {role:<18} {who['full_name']:<12} {who['email']}")


if __name__ == "__main__":
    main()
