# Design coverage check + missing screens (v0.1)

**Owner:** Sarim · **Date:** 21 Oct 2026 · **Figma:** page `02 · App Designs (Hi-Fi)`

Every functional requirement group in SRS v1.0 was compared with the 57 hi-fi screens on `dev` (and Figma). Six screens were missing, so they were designed here as v0.1, in the same style as the other sets.

## New screens in this folder

| # | Screen | App | Requirement | Backend today |
|---|---|---|---|---|
| 07b | Switch Dependent — sheet opened from "tap to switch" on Home (07); pick whose care you are viewing, or link another Dependent | Guardian | FR-B4 | Exists (linkage list, Task 1.5) |
| 16 | Analytics (**v0.3**, 22 Oct, matched to `analytics_contract.md`, Task 7.1) — 7 / 30 / 90 days; medicine taken: rate, taken / missed / waiting, a bar per day, change vs the period before, full days in a row ("No data yet" instead of 0 %); vitals per metric with average, latest and trend wording (Going up / Going down / Steady / Not enough readings yet), numbers only; link to Summary reports. The wellness-check card is removed (not part of FR-Q1 or the contract) | Guardian | FR-Q1 | Built (Task 7.1) |
| 16b | **Summary reports** (new, v0.2, `reports_contract.md`, Task 7.2) — Off / Weekly / Monthly per Guardian, make one now (7 / 14 / 30 days), my reports with PDF download; only my own; parts without permission left out | Guardian | FR-Q2 | Built (Task 7.2) |
| 30 | Settings (**v0.3**, 2 Dec) — profile and Verified status, language, large text, notifications, audit log, permissions, **Change password**, about, **Log out**, Close my account | Guardian | FR-P2, FR-P4, FR-N3, FR-O1, SEC-07 | Profile from `GET /auth/me`; Change password → 30d (`change_password_contract.md`); log out → 30f (`logout_contract.md`, signs out every phone) |
| 30d | **Change password** (new, v0.1, 2 Dec) — current, new and confirm password, rules under the new field, "your other phones are signed out" note | Guardian | SEC-07 | `POST /auth/change-password` (`change_password_contract.md`), merged and live 1 Dec |
| 30e | **Change password: states** (new, v0.1) — wrong current password (403), new password breaks a rule (422), too many tries (429), done (200 with a new token pair) | Guardian | SEC-07 | same contract |
| 30f | **Log out confirmation** (new, v0.1) — sheet on Settings: signed out on every phone, no alerts until you log in again, Stay logged in is the default button | Guardian | SEC-06 | `POST /auth/logout` (`logout_contract.md`) |
| 30b | Close my account (**v0.2**, `account_contract.md`, Task 6.7) — reopen for 60 days, signed out everywhere, links end; a Primary with an active Dependent must close the Dependent first (`409 CLOSE_DEPENDENTS_FIRST`); password only | Guardian | FR-O1 | Built (Task 6.7) |
| 30c | **Close Dependent** (new, v0.2) — Primary only; Dependent signed out, every Guardian loses access, doctor links stop, open alerts closed, data deleted after 60 days; reopen within 60 days | Guardian | FR-O1 | Built (Task 6.7) |
| 31 | Audit log (**v0.2**, `audit_contract.md`, Task 6.6) — newest first, the server's readable `label` + who did it + time, filters Who (actor) and When (period); Primary only, read-only; messages, locations and band readings are not listed | Guardian | FR-N3 | Built (Task 6.6) |
| 32 | My settings — big Language and Text size buttons, Show my ID (opens 05), who looks after me, log out with confirmation | Dependent | FR-P1, FR-P2, FR-P4 | Exists (`/auth/me`, linkage) |
| 32b | **Log out confirmation, Dependent** (new, v0.1) — large-text sheet from "Log out" on 32: no more alarms and calls on this phone, signed out on all phones | Dependent | SEC-06 | `POST /auth/logout` |

Files: `Humsafar_Design_<number>_<Screen>_v<version>.png` (07b, 30, 32 are v0.2 after the colour update; 16 is v0.3; 16b, 30b, 30c, 31 are v0.2) and `Humsafar_Design_Coverage_Overview_v0.3.png` (rebuilt from the latest versions).

## Coverage matrix (SRS v1.0 → screens)

| Requirement | Screens | Status |
|---|---|---|
| FR-A1 Registration, Guardian hierarchy | 01, 02, 03 | Covered |
| FR-A2 Dependent KYC | 04 | Covered |
| FR-A3 Guardian verification | 06 | Covered |
| FR-A4 Permission dashboard | 10, 15e, 17g | Covered |
| FR-B1 Linkage | 05, 09 | Covered |
| FR-B2 Guardian cap | 10 ("1 left") | Covered |
| FR-B4 Several Dependents per Guardian | 07, **07b** | Covered now |
| FR-C1 Location tracking | 11, 11b, Dependent home banner | Covered |
| FR-C2, C3 Safe zones and alerts | 11b, 12, 12b | Covered |
| FR-C4 Location history | 11c | Covered |
| FR-D1 Missed dose | 08b | Covered |
| FR-D2 Panic | 20, 21, 21b, 07 | Covered |
| FR-D3 Remote alarm | 14, 24 | Covered |
| FR-D4 Wellness check | 13b, 22 | Covered |
| FR-D5 Escalation chain | 08 | Covered |
| FR-D6 Fall detection (Optional) | — | Not designed: optional and not on the roadmap; a "possible fall" alert would reuse 08 |
| FR-R1 External emergency contact | 14 | Covered |
| FR-L1, L2 Battery and connection | 07, 11 | Covered |
| FR-E1 Text messages | 17, 17b, 25, 25b | Covered |
| FR-E2 Calls | 17d, 17e, 17f, 25d | Covered |
| FR-E4 Urgent voice messages | 17c, 25c | Covered |
| FR-E5 Bridge call (Optional) | — | Not designed: optional / stretch |
| FR-M1, M2 Notifications and "seen" | 08 | Covered |
| FR-F1 Medicine schedule and two-step confirm | 13, 23, 23b | Covered |
| FR-G1 Vault and export | 15, 15b, 15c | Covered |
| FR-G2 Record types per Secondary | 15e | Covered |
| FR-G3 Doctor link | 15f | Covered |
| FR-G4 Appointments | 15d | Covered |
| FR-H1 Manual vitals | 26, 26b, 28 | Covered (re-check after Task 5.3) |
| FR-H2 Band | 27, 27b | Covered (re-check after Task 5.4) |
| FR-I1 Directory | 18 | Covered |
| FR-J1 Home care requests | 18b, 18c | Covered |
| FR-I2/J2 Activity log | 18d | Covered |
| FR-K1 Camera and viewing notice | 19, 19c, 29, 29b | Covered |
| FR-K2 Event clips | 19b | Covered |
| FR-N1, N2 Encryption | — | No screen needed |
| FR-N3 Audit log, viewable by the Primary | **31** | Covered now |
| FR-O1 Data retention and deletion | 19b note, 30b, 30c | Covered |
| FR-P1 Dependent Mode | 20–25d, 28, 29, **32** | Covered |
| FR-P2 Large text and high contrast | Aa on every screen, **30**, **32** | Covered |
| FR-P4 Urdu | EN\|UR on every screen, UI text sheet, **30**, **32** | Covered |
| FR-Q1 Analytics | **16** | Covered now |
| FR-Q2 Summary reports (Optional) | 16b | Covered (built in Task 7.2) |
| (not in SRS) Settings, log out, profile | **30**, **32** | Covered now |
| (not in SRS) Change password (SEC-07), log out everywhere (SEC-06) | **30**, **30d**, **30e**, **30f**, **32b**, 02b | Designed 2 Dec; backend merged and live 1 Dec; screens wait for Talha |

## Open points
1. ✅ **Close account** is built (Task 6.7). A Primary must close the Dependent first, so the "who becomes Primary" question does not arise (clarification 159).
2. ✅ **Audit log (31)** matches Task 6.6. The action text comes from the server in English (`label`); the app translates it by `action` name.
3. ✅ **Analytics (16)** and **Summary reports (16b)** match Tasks 7.1 and 7.2.
4. **How the Dependent reaches My settings (32):** suggested from the "More" link on Home (20); no gear icon, to keep the Dependent home simple.
5. Urdu is shown as "Urdu" in the language buttons of 32 only because the PNG export has no Urdu font; in the app the button says اردو.

## Colour update (30 Oct 2026)
All screens in this folder now use the **style guide v0.2 colours**: old red `#DC2626` → `#B91C1C` and old grey `#64748B` → `#475569` (NFR-08 contrast fix). **Colours only, no layout or text change.** Updated screens:

| # | Screen | Version |
|---|---|---|
| 07b | Switch Dependent | v0.1 → **v0.2** |
| 30 | Settings | v0.1 → **v0.2** |
| 32 | My settings | v0.1 → **v0.2** |

Overview rebuilt from the latest versions: v0.2 → **v0.3**. Editable SVG sources of every screen in this folder are in `svg/` (same names as the PNGs, `.svg`); use them for Figma import.


## Change password and log out (2 Dec 2026) — for Talha

New screens **30d, 30e, 30f, 32b** (this folder) and **02b** (`../1.12_identity_access/`), and **30 Settings v0.3** (new row "Change password" in ACCOUNT; v0.2 is replaced). Contracts: `docs/api/change_password_contract.md` and `docs/api/logout_contract.md`. UI text: `../ui_text/Humsafar_UI_Text_EN_UR_v0.9.xlsx` (33 new lines, Urdu is a draft).

| Rule | Where |
|---|---|
| **Change password is Guardian only** (a row in Settings 30). The Dependent has no password screen in My settings 32; a Guardian helps if the Dependent forgets it (forgot password by e-mail or SMS is not built, a known limitation) | 30, 32 |
| Three fields: current, new, confirm. **Confirm is checked on the phone only**; the server gets just `current_password` and `new_password` | 30d |
| Rules under the New field (8+ characters, not a common password, different from the current one). A rule error from the server (`422`, `fields[0].field` = `new_password`) replaces them and shows under the New field | 30d, 30e 2 |
| **Wrong current password is `403 WRONG_PASSWORD`**: message under the Current field, **never sign the person out** (a `401` would). `422 PASSWORD_UNCHANGED` shows under the New field | 30e 1, 2 |
| `429 TOO_MANY_REQUESTS` (8 wrong current passwords in 5 minutes): red banner with the wait from `retry_after_s`, button disabled until then | 30e 3 |
| `200`: **replace the stored access and refresh token with the new pair from the answer**, go back to Settings, show the snackbar "Password changed. Your other phones were signed out." This phone stays signed in | 30e 4 |
| **Log out signs out every phone** (`POST /auth/logout`). The confirmation says so and warns that alerts, calls and messages stop until the next log in. **"Stay logged in" is the filled default**, "Log out" is the outline button, so a Guardian or Dependent does not switch off alarms by a wrong tap | 30f, 32b |
| **Always delete the stored tokens and go to Log in, even if the call fails** (for example no internet) | 30f, 32b |
| **`401 TOKEN_REVOKED`** on any call (another phone logged out or the password was changed): delete the tokens, go to Log in and show the "You were signed out" notice; nothing to retry, the refresh token fails the same way. Use the design text, not the server message | 02b |
| Wording: the buttons say "Log out" / "Log in"; the state says "signed out" / "signed in" (as in 30b) | all |

Not designed: forgot password (N-19 in the change-password contract is a different thing from N-19 "clear or delete notices" in the QA findings; the forgot-password limitation gets its own code in the Drift Register).
