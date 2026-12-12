"""Camera token check (task 6.10 prep): does the server give REAL ZegoCloud tokens for the camera room?

It uses the demo family (see seed_demo.py) through the real API:
  1. Ammi (the Dependent, i.e. the camera phone) pairs a camera, if none is paired yet.
  2. Ali (Primary Guardian) opens the stream  -> a VIEWER token.
  3. Ammi's phone sends a heartbeat           -> a PUBLISHER token (only while someone watches).
  4. It checks: provider is "zego" (not "mock"), both tokens start with "04", the two tokens are different,
     the user_id of the publisher is camera-<dependent id>, and the expiry time is in the future.
No token value is printed (only its length), so the output is safe to paste.
It cleans up after itself: it ends the viewing, and removes the camera only if this script paired it.

Run from the backend folder:
    python scripts\\camera_token_check.py                         (the hosted server)
    python scripts\\camera_token_check.py http://127.0.0.1:8000   (a local server)
"""

import base64
import struct
import time
from datetime import datetime, timezone

import seed_demo as s


def need(ok, text):
    print(("  PASS  " if ok else "  FAIL  ") + text)
    return ok


def token_facts(token):
    """Only what can be read WITHOUT the secret: starts with 04, valid base64, and the expiry time inside."""
    if not isinstance(token, str) or not token.startswith("04"):
        return False, None
    try:
        raw = base64.b64decode(token[2:], validate=True)
        expire = struct.unpack("!q", raw[:8])[0]
    except Exception:  # noqa: BLE001
        return False, None
    return True, expire


def main():
    print(f"Server: {s.BASE}")
    print("Preparing the demo family...")
    s.main()
    code, r = s.sign_in(s.ALI)
    ali = r["access_token"]
    code, r = s.sign_in(s.AMMI)
    ammi, dep = r["access_token"], r["user"]["user_id"]

    results = []
    code, cam = s.call("GET", f"/dependents/{dep}/camera", None, ali)
    paired_by_me = False
    if not (code == 200 and cam.get("paired")):
        code, cam = s.call("POST", f"/dependents/{dep}/camera", {"name": "Token check"}, ammi)
        paired_by_me = code in (200, 201)
        results.append(need(paired_by_me, f"camera pairing ({code})"))
    else:
        print("  (a camera was already paired; it will be left as it is)")

    try:
        # A heartbeat needs the camera to be online, so send one first (nobody watching: no token expected).
        code, hb = s.call("POST", f"/dependents/{dep}/camera/heartbeat", {}, ammi)
        results.append(need(code == 200 and hb.get("should_publish") is False, f"idle heartbeat says 'do not publish' ({code})"))

        code, st = s.call("GET", f"/dependents/{dep}/camera/stream", None, ali)
        results.append(need(code == 200, f"Guardian opens the stream ({code})"))
        view = (st or {}).get("join") or {}
        ok, exp_v = token_facts(view.get("token"))
        results.append(need(view.get("provider") == "zego", f"viewer provider is '{view.get('provider')}' (must be zego, not mock)"))
        results.append(need(ok, f"viewer token starts with 04 and decodes (length {len(view.get('token') or '')})"))
        results.append(need(bool(exp_v) and exp_v > time.time(), "viewer token has not expired"))

        code, hb = s.call("POST", f"/dependents/{dep}/camera/heartbeat", {}, ammi)
        results.append(need(code == 200 and hb.get("should_publish") is True, f"heartbeat while watched says 'publish' ({code})"))
        pub = (hb or {}).get("join") or {}
        ok, exp_p = token_facts(pub.get("token"))
        results.append(need(pub.get("provider") == "zego", f"publisher provider is '{pub.get('provider')}'"))
        results.append(need(ok, f"publisher token starts with 04 and decodes (length {len(pub.get('token') or '')})"))
        results.append(need(bool(exp_p) and exp_p > time.time(), "publisher token has not expired"))
        results.append(need(pub.get("user_id") == f"camera-{dep}", "publisher user_id is camera-<dependent id>"))
        results.append(need(bool(view.get("token")) and view.get("token") != pub.get("token"), "viewer and publisher tokens are different"))
        results.append(need(view.get("room_id") == pub.get("room_id") and bool(view.get("room_id")), "both use the same room"))
        results.append(need(str(view.get("app_id", "")).isdigit() and view.get("app_id") == pub.get("app_id"), "app_id is a number and the same for both"))
    finally:
        s.call("DELETE", f"/dependents/{dep}/camera/stream", None, ali)
        if paired_by_me:
            s.call("DELETE", f"/dependents/{dep}/camera", None, ammi)

    print("\nRESULT:", "ALL PASS" if all(results) else "SOMETHING FAILED (see FAIL lines)")
    print("Note: this proves the SERVER gives real-format tokens. That ZegoCloud accepts them is proven by the app logging in to the room.")


if __name__ == "__main__":
    main()
