# Performance test 8.2: server part (NFR-01 and NFR-06)

Run on **Tue 1 Dec 2026, about 2:15 am Pakistan time**, by Abdullah, with `backend/scripts/perf_check.py`.

**Setup.** The hosted server `humsafar-api` on Render (free plan, Singapore), in `ENVIRONMENT=production`, with the real Firebase push provider. The script ran on a laptop in Karachi. **Every time below includes the internet trip from Karachi to Singapore (about 300 ms)**, so the server alone is faster than these numbers.

## NFR-01: command latency (server part)

> NFR-01: Remote commands (Remote Alarm, Panic Mode notification) shall initiate on the Dependent's device within 2 seconds of the Guardian's command, over a standard 4G connection.

**What was measured.** How long the server takes to answer the Primary Guardian's "start remote alarm" command. The answer comes after the server has saved the alarm and run the push step. The Dependent had a fake phone token, so the push step really ran and Firebase refused the token. 20 commands, one after the other; each alarm was stopped before the next.

| Number | Value |
|---|---|
| Runs | 20 |
| Median | 366 ms |
| 95th percentile | 432 ms |
| Worst | 551 ms |
| Runs over 2 seconds | 0 |

**Result: the server part is far under 2 seconds on every run.**

**Not measured here (open):**
- The delivery to the phone over 4G and the time until the alarm shows on the Dependent's phone. This needs a real two-phone test with a stopwatch (Sarim).
- An earlier trial run of the same script had one run of 3.4 seconds. It did not repeat in the final run. A possible cause is the server's first connection to Firebase after a restart, but this was not proven.
- The Render free plan puts the server to sleep after a period of no use, and the first request after sleep can take 50 seconds or more. Before a demo, wake the server first (open `/health`).

## NFR-06: scalability (3 Guardians)

> NFR-06: The system shall support exactly 3 concurrent Guardian connections monitoring a single Dependent without performance degradation.

**What was measured.** One Dependent with exactly 3 linked Guardians (1 Primary and 2 Secondary, the system maximum). Each Guardian read the Dependent's latest location, location history, latest vitals and own notification inbox, 30 rounds each. First one Guardian alone, then all 3 at the same time.

| | 1 Guardian | 3 Guardians at once |
|---|---|---|
| Requests | 120 | 360 |
| Median | 296 ms | 302 ms |
| 95th percentile | 331 ms | 364 ms |
| Worst | 423 ms | 478 ms |
| Answers | all 200 | all 200 (360 of 360) |

**Result: no errors, and 3 Guardians were about 10% slower at the 95th percentile than 1 Guardian. No real degradation.**

Note: the remote alarm status is Primary-only by design (FR-D3), so it was not part of the Secondary Guardians' reads.

## NFR-02: battery (not a server test)

Background battery use of at most 5% per hour is measured on the Dependent's phone. Still open (Sarim and Talha).

## How to run it again

From the `backend` folder, with the virtual environment on:

```
python scripts\perf_check.py                          (the hosted server)
python scripts\perf_check.py http://127.0.0.1:8000    (a local server)
```

The script builds its own demo family (Ali, Ammi, Sara, Omar) through the real API, and it is safe to run again.
