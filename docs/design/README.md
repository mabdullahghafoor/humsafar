# design/ — Screen designs

**Owner:** Sarim

The working design lives in Figma (file: *Humsafar – App Design*). This folder holds exported snapshots (PNG) for each task, so the repo has a record of what each screen was built from. Each subfolder has its own README that maps the screens to the SRS requirements and API contracts.

**Contents**

| Folder | Task | What is in it | For Talha's task |
|---|---|---|---|
| `handoff/` | — | **Start here for integration.** Design handoff v1.0: theme tokens (also as `humsafar_design_tokens.dart`), rules, design → app screen map, theme fixes, screens not built yet | integration, 7.5 |
| `0.7_wireframes/` | 0.7 | Low-fidelity wireframes, 24 screens (v0.1). **Superseded by the hi-fi screens; do not build from them** | history only |
| `1.12_identity_access/` | 1.12 | Splash and launch (00, 00b, v0.1), welcome (v0.4, v2.0 logo, no tagline line; 00 and 00b still show the v1 logo, take the logo from `assets/brand/`), log in, create account, KYC, share ID, verify account, link a Dependent, permissions + style guide (v0.2) | 1.8–1.11, 2.5 |
| `2.8_map_geofence/` | 2.8 | Live Map, location history, safe zones, edit safe zone (v0.2) | 2.6 |
| `3.9_safety_screens/` | 3.9 | Dependent Mode (home, panic, wellness check, medicine time, alarm) + Guardian home, alerts, care schedules, emergency settings (v0.2; 08 Alerts v0.3 with the Notices tab, new 08c; 24 Alarm v0.1; **12 Dec:** new states 14b Alarm ringing and 24b No alarm) | 3.10–3.15 |
| `4.9_communication/` | 4.9 | Messages, chat, urgent voice, calls (Guardian and Dependent) (v0.2) | 4.6–4.8 |
| `5.9_records_vitals_band/` | 5.9 | Medical vault, add record, export, appointments, record access, doctor links, vitals, band not sending, my health, band (v0.3, matched to `records_contract.md`, `appointment_contract.md`, `vitals_contract.md` and `wearable_contract.md`; **12 Dec:** new state 27c Band not paired) | 5.6–5.8 |
| `6.11_directory_camera/` | 6.11 | Directory, home care, request a visit, activity log, camera screens (v0.2: 18–18e and 19–19d, 29, 29b, matched to `directory_contract.md`, `booking_contract.md` and `camera_contract.md`; **12 Dec:** 18 Directory v0.3, no Sample labels) | 6.8–6.10 |
| `coverage/` | — | Design coverage check (every SRS requirement → screen) + screens that were missing: 07b Switch Dependent, 16 Analytics (v0.3), 16b Summary reports, 30 Settings, 30b Close my account, 30c Close Dependent, 31 Audit log (v0.2), 32 My settings; **2 Dec:** 30 Settings v0.3, new 30d Change password, 30e states, 30f and 32b Log out confirmations (SEC-07, SEC-06), and 02b in `1.12_identity_access/` | 7.3 and later, change password and log out |
| `ui_text/` | — | All fixed screen text in English and Urdu with suggested localisation keys (v0.10, 659 lines) | 7.4 |

**Colours:** the style guide v0.2 tokens are the reference. **Since 30 Oct 2026 all hi-fi screens use them**: the 47 screens that still showed the old red `#DC2626` and grey `#64748B` were updated to `#B91C1C` and `#475569` (NFR-08 contrast fix) as a new version, colours only, layouts unchanged (see "Colour update" in each folder README). The design handoff v1.0 note about 47 old-colour PNGs is now resolved.

**SVG sources:** each hi-fi folder has an `svg/` subfolder with the editable source of every screen (same file name, `.svg`). Figma imports these as editable layers; the PNGs are the exported snapshots.

**File naming:** `Humsafar_Design_<number>_<Screen>_v<version>.png`, e.g. `Humsafar_Design_15f_Doctor_links_v0.2.png`. Screen numbers match the Figma frame names (page *02 · App Designs (Hi-Fi)*).

**Design vs app:** comparisons of built screens against these mockups: `docs/qa/results/debug-apk-1.9.1/Humsafar_QA_Design_vs_App_debug-apk-1.9.1_v1.0.pdf` (first, UI-01 to UI-13), `docs/qa/results/debug-apk-1.9.5/Humsafar_QA_Design_vs_App_debug-apk-1.9.5_v1.1.pdf` and the latest, `docs/qa/results/debug-apk-1.9.8/Humsafar_QA_Design_vs_App_debug-apk-1.9.8_v1.2.pdf` (findings up to UI-30). Points that need a team decision before the mockups or the app change: the Home model (UI-03), the top bar (UI-04) and the Settings screen 30 (the app uses a top-bar menu).

**Figma file:** https://www.figma.com/design/fpY8fd72McW3iVS0PydHtw/Humsafar-App-Design (view access: Abdullah, Talha). Page *02 · App Designs (Hi-Fi)* holds only the current screens; prototype flow *Splash → Launch* shows the start-up animation. Older versions are kept outside the repo.
