# reports/ — Final documents and presentation

**Owner:** Sarim

Finished documentation PDFs, the documentation refresh (Task 7.6), consistency check (Task 10.1), presentation slides (Task 10.2) and demo script (Task 10.3).

**Contents**

| File | Task | Status |
|---|---|---|
| `Humsafar_Doc_Drift_Register_v0.15.pdf` | 7.6 (started early) | Places where the locked documents no longer match what is built or decided, with the suggested correction and who confirms. Kept up to date as the build goes on. v0.15 (10 Dec): 48 rows (11 for the supervisor); D-13, D-23, D-24 and D-47 updated (band tests of 8 and 9 Dec, 1.9.8 installed), no new rows. v0.14 (2 Dec): 48 rows (11 for the supervisor); D-10 and D-45 now Agreed (supervisor approved the custom band in writing on 1 Dec, per Abdullah; Talha confirmed minSdk 24 is intentional); D-46 corrected (the band offers the standard Heart Rate service and a custom Humsafar service, no Battery service); D-12 (3 LEDs not built, no battery value), D-13 (chip, sensors, firmware v0.1) and D-11 updated; new rows D-47 (logout and change password sign out every phone, endpoints not in the SDS) and D-48 (forgot password not built). v0.13 (1 Dec, evening): 46 rows (13 for the supervisor); new row D-46 (the band is a custom ESP32 band with a custom Bluetooth service and a 9-byte packet, not the standard Heart Rate and Battery services named in the SRS, Reference Guide and Hardware document); D-13 and D-23 say the Bluetooth link between the band and the app has not been tested, only the cable with an Arduino. v0.12 (1 Dec, later): 45 rows (12 for the supervisor); new row D-45 (the app is built for Android 7.0 and up, minSdk 24, while the SRS, NFR-12 and the Hardware document say Android 8.0, API 26; nothing below Android 9 tested), the other rows stand. v0.11 (1 Dec): 44 rows, no new rows; D-04 (file loss fixed on the server, PR #149, verified 1 Dec; files from before 30 Nov not covered), D-15 (F-29 re-checked 1 Dec, still open) and D-24 (F-26 verified) updated. v0.10 (28 Nov): 44 rows, no new rows; D-02 (database decision dates), D-04 (file loss still happening, fix planned 1 Dec), D-13 (band firmware v0.2), D-15 (ZegoCloud plan decision 30 Nov, F-29 open on 1.9.6), D-24 and D-44 updated. v0.9 (27 Nov, later): 44 rows (12 for the supervisor), no new rows; D-01 and D-02 now point to the new diagrams D1 v0.5 and D2 v0.2, D-24 updated with ICP-5 v1.1, two wording slips of v0.8 corrected. v0.8 (27 Nov): updated D-02 (new database until 24 Dec), D-04, D-13, D-15, D-23 (band), D-24 (checkpoints so far), D-33 and D-44. v0.7 (23 Nov) added D-44 (mock SMS phone code on the staging server). |
| `Humsafar_Design_History_v1.0.pdf` | 0.7, 1.12 – 6.11 | How the screens grew from the wireframes to the current hi-fi versions and the splash (timeline, four screens step by step, why each round changed them). Keeps the design process visible now that older versions live outside the repo. |

The slide deck and demo script are early drafts outside the repo; they are added here when finished, after the build and testing phases.

Working Word files are kept in Google Drive (`Humsafar`).
