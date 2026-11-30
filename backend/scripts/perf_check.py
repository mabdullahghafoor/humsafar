"""Performance check (task 8.2), the server part of two requirements:

  NFR-01  a remote alarm command starts within 2 seconds. Measured here: how long the server takes to answer
          the Guardian's alarm command (it also runs the push step). The phone and 4G part is measured by hand.
  NFR-06  3 Guardians can watch one Dependent at the same time without slowdown. Measured here: one Guardian
          alone, then 3 Guardians at once, reading the same Dependent.

NFR-02 (battery) is not a server test; it is measured on the Dependent's phone.

It uses the demo family (see seed_demo.py) and adds a third Guardian, Omar. Safe to run again.
Times from your laptop include your internet trip to the server. Run it on a local server too, to compare.

Run from the backend folder:
    python scripts\\perf_check.py                         (the hosted server)
    python scripts\\perf_check.py http://127.0.0.1:8000   (a local server)
"""

import math
import statistics
import sys
import threading
import time
from collections import Counter

import seed_demo as s  # the demo family and the small HTTP helper

OMAR = {"email": "demo.omar@example.com", "phone": "03001110094", "full_name": "Omar Raza"}
FAKE_TOKEN = "perf-check-" + "x" * 60  # not a real phone: Firebase refuses it, but the push step still runs
ALARM_RUNS = 20
ROUNDS = 30  # each Guardian reads 4 screens' data, this many times


def timed(method, path, body=None, token=None):
    t = time.perf_counter()
    try:
        code, r = s.call(method, path, body, token)
    except Exception as e:  # noqa: BLE001  (a refused or timed-out connection)
        return -1, {"error": str(e)}, (time.perf_counter() - t) * 1000
    return code, r, (time.perf_counter() - t) * 1000


def stats(label, times):
    t = sorted(times)
    n = len(t)
    p95 = t[max(0, math.ceil(0.95 * n) - 1)]
    print(f"  {label}: n={n}  median={statistics.median(t):.0f} ms  p95={p95:.0f} ms  max={t[-1]:.0f} ms")
    return p95


def login(who):
    code, r = s.sign_in(who)
    if code != 200:
        s.stop(f"sign in {who['full_name']}", code, r)
    return r["access_token"], r["user"]["user_id"]


def ensure_omar(ali_token, dep):
    code, _ = s.sign_in(OMAR)
    if code != 200:
        code, inv = s.call("POST", f"/dependents/{dep}/guardians/invite", {"phone": OMAR["phone"]}, ali_token)
        if code != 200:
            s.stop("invite Omar (is the limit of 3 Guardians already used by other people?)", code, inv)
        code, r = s.register(OMAR, "guardian", invite_token=inv["invite_token"])
        if code != 201:
            s.stop("register Omar", code, r)
    token, gid = login(OMAR)
    code, r = s.call("POST", "/guardians/me/verify-cnic", {"cnic": "42101-3456789-1"}, token)
    print("   Omar identity check:", code, r.get("verified"))
    return token, gid


def reader(token, paths, out, start):
    start.wait()
    for _ in range(ROUNDS):
        for p in paths:
            code, _r, ms = timed("GET", p, None, token)
            out.append((code, ms))


def run_readers(tokens, paths):
    start = threading.Barrier(len(tokens))
    outs = [[] for _ in tokens]
    threads = [threading.Thread(target=reader, args=(tok, paths, out, start)) for tok, out in zip(tokens, outs)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    return [item for out in outs for item in out]


def main():
    print(f"Server: {s.BASE}")
    print("Preparing the demo family (3 Guardians)...")
    s.main()  # Ali, Ammi, Sara (safe to run again)

    ali, _ = login(s.ALI)
    ammi, dep = login(s.AMMI)
    sara, sara_id = login(s.SARA)
    omar, omar_id = ensure_omar(ali, dep)

    for gid in (sara_id, omar_id):
        for module in ("live_location", "health_records"):
            code, r = s.call("PUT", f"/dependents/{dep}/permissions/{module}", {"guardian_id": gid, "granted": True}, ali)
            if code != 200:
                print(f"   permission {module} for a Secondary: {code} {json_short(r)}")

    for _ in range(3):  # wake a sleeping free server first, so the first request is not slow
        timed("GET", "/health")

    # ------------------------------------------------------------------ NFR-01
    print("\nNFR-01: remote alarm command, server part (the Guardian presses the button until the server answers)")
    s.call("PUT", "/devices/push-token", {"token": FAKE_TOKEN}, ammi)  # so the push step really runs
    timed("POST", f"/dependents/{dep}/alarm/stop", None, ali)  # start clean
    alarm_times, problems = [], 0
    for _ in range(ALARM_RUNS):
        code, r, ms = timed("POST", f"/dependents/{dep}/alarm", {"duration_s": 10}, ali)
        if code == 201 and not r.get("already_active"):
            alarm_times.append(ms)
        else:
            problems += 1
            print("   unexpected answer:", code, json_short(r))
        timed("POST", f"/dependents/{dep}/alarm/stop", None, ali)
    s.call("DELETE", "/devices/push-token?token=" + FAKE_TOKEN, None, ammi)
    if alarm_times:
        stats("alarm command", alarm_times)
        slow = alarm_times.index(max(alarm_times)) + 1
        print(f"  first run: {alarm_times[0]:.0f} ms (the first push after a server start also connects to Firebase)")
        print(f"  slowest run was number {slow} of {len(alarm_times)}")
        if len(alarm_times) > 1:
            stats("without the first run", alarm_times[1:])
    ok1 = bool(alarm_times) and problems == 0 and max(alarm_times) < 2000
    print("  Result: server part " + ("is under 2 seconds on every run" if ok1 else "NEEDS A LOOK (see numbers above)"))

    # ------------------------------------------------------------------ NFR-06
    print("\nNFR-06: 3 Guardians reading the same Dependent (location, location history, vitals, inbox)")
    # the alarm status is left out on purpose: the remote alarm is Primary-only (FR-D3), Secondary Guardians are refused
    paths = [f"/dependents/{dep}/location", f"/dependents/{dep}/location/history", f"/dependents/{dep}/vitals/latest", "/notifications"]
    one = run_readers([ali], paths)
    three = run_readers([ali, sara, omar], paths)
    p95_one = stats("1 Guardian alone   ", [ms for _c, ms in one])
    p95_three = stats("3 Guardians at once", [ms for _c, ms in three])
    codes = Counter(c for c, _ms in three)
    bad = sum(n for c, n in codes.items() if c < 0 or c >= 500)
    denied = sum(n for c, n in codes.items() if c in (401, 403))
    print(f"  answers with 3 Guardians: {dict(codes)}")
    if denied:
        print("  NOTE: some requests were refused (401/403). A permission may be missing for a Secondary Guardian.")
    ok2 = bad == 0 and p95_three < 2000
    print(f"  3 Guardians vs 1: p95 {p95_three:.0f} ms vs {p95_one:.0f} ms (ratio {p95_three / max(p95_one, 1):.1f})")
    print("  Result: " + ("no server errors and p95 under 2 seconds" if ok2 else "NEEDS A LOOK (see numbers above)"))

    print("\nNFR-02 (battery, 5% per hour) is not a server test: it is measured on the Dependent's phone.")


def json_short(r):
    import json

    return json.dumps(r)[:200]


if __name__ == "__main__":
    main()
