# 3.9 — High-fidelity mockups: Dependent Mode + Guardian alert screens (v0.1)

**Task:** 3.9 · **Owner:** Sarim · **Source:** Figma *Humsafar – App Design*, page `02 · App Designs (Hi-Fi)`. Same style as 1.12 (see `../1.12_identity_access/README.md`).

## Dependent Mode (for Talha's 3.10 – 3.13)
| # | Screen | Requirements | Contract |
|---|---|---|---|
| 20 | Home — the 3 safety actions, one tap each. **v0.2 (21 Oct):** when a dose is due, the medicine button becomes "I took my medicine · Step 1 of 2" and opens Confirm medicine (23b) directly | FR-P1, NFR-07, FR-F1 | — |
| 21 | Panic — press and hold 2 s | FR-D2 | `panic_contract.md` |
| 21b | Help is coming — how many Guardians were told, one shared "A Guardian has seen it" status, "I am safe now". **v0.2 (21 Oct):** the per-Guardian Told / Seen chips are removed (the panic API returns only a `notified` count and one `acknowledged_at`), and the SMS note now says **5 minutes** (Panic tells all Guardians at once, so it reaches the external contact after the first 5-minute timer, `escalation_contract.md`). Found by Talha during 3.11. | FR-D2 | `panic_contract.md` (resolve) |
| 22 | Wellness check — "Are you OK?" with countdown | FR-D4 | `wellness_contract.md` |
| 23 | Medicine time — step 1 "I took it" | FR-F1.3 | `medication_contract.md` |
| 23b | Confirm medicine — step 2 + taken state | FR-F1.3 | `medication_contract.md` |
| 24 | Alarm ringing — stop / call | FR-D3 | `alarm_contract.md` |
| 24b | **No alarm** (new, 12 Dec, v0.1) — empty state when no alarm is active: "No alarm right now", the Guardian can ring this phone, Call button | FR-D3 | `alarm_contract.md` |

## Guardian (for Talha's 3.14, 3.15)
| # | Screen | Requirements | Contract |
|---|---|---|---|
| 07 | Home — panic banner, status tiles, alerts, quick actions | FR-B4.2, FR-M1 | `notification_contract.md` |
| 08 | Alerts — open alerts with chain level, "I've seen it" | FR-M2, FR-D5 | `escalation_contract.md` |
| 08b | Missed dose — what happens next, extend / escalate | FR-D1 | `medication_contract.md` |
| 13 | Care schedules — medicines | FR-F1 | `medication_contract.md` |
| 13b | Wellness check times + grace period | FR-D4 | `wellness_contract.md` |
| 14 | Emergency settings — remote alarm (Primary only) + external contact | FR-D3, FR-R1 | `alarm_contract.md`, `emergency_contact_contract.md` |
| 14b | **Emergency settings, alarm ringing** (new, 12 Dec, v0.1) — the Ring alarm button becomes a red **Stop alarm · 0:48 left** while the alarm rings on the Dependent's phone | FR-D3 | `alarm_contract.md` |

## Design choices to note (Talha can push back)
- **Medicine in 2 taps (v0.2 of screen 20, 21 Oct):** the SRS asks for a two-step dose confirmation (FR-F1) and every safety action within 2 taps from Home (NFR-07). Home → 23 → 23b would be 3 taps, so when a dose is due the Home button itself is step 1 ("I took my medicine") and opens 23b (step 2). Screen 23 is still used when the Dependent opens the reminder notification. Screen 20 v0.2 also uses the style guide v0.2 colours (Panic red `#B91C1C`, white text under PANIC for contrast).
- **Panic is press-and-hold for 2 s** on screen 21 to stop accidental alerts. Home → Panic → hold stays within the 2-tap rule (NFR-07). The server call is still the single `POST /panic`.
- **Wellness "I need help"** opens the Panic screen (no separate endpoint needed).
- **Missed dose "Give more time"** uses the contract default of 30 min (`extend`, 5–120 allowed); "Tell other Guardians now" = `escalate`.
- **"I've seen it"** = acknowledge; it stops the escalation chain.
- Red is used only for Panic and critical states. Dependent screens use 22–38 px text and 96–200 px tall buttons.

## Colour update (30 Oct 2026)
All screens in this folder now use the **style guide v0.2 colours**: old red `#DC2626` → `#B91C1C` and old grey `#64748B` → `#475569` (NFR-08 contrast fix). **Colours only, no layout or text change.** Updated screens:

| # | Screen | Version |
|---|---|---|
| 07 | Home | v0.1 → **v0.2**; v0.3 (18 Dec: top bar redrawn to the built app icons) |
| 08 | Alerts | v0.1 → v0.2 → **v0.3** (27 Nov: third tab **Notices** added, as built to fix F-28; design vs app finding UI-08) |
| 08b | Missed dose | v0.1 → **v0.2** |
| 08c | Alerts · Notices tab (standard notices: emergency contact messaged, phone offline, home-care request, band not sending) | **v0.1** (new, 27 Nov) |
| 13 | Care schedules | v0.1 → **v0.2** |
| 13b | Wellness checks | v0.1 → **v0.2** |
| 14 | Emergency settings | v0.1 → **v0.2** |
| 21 | Panic | v0.1 → **v0.2** |
| 22 | Wellness check | v0.1 → **v0.2** |
| 23 | Medicine time | v0.1 → **v0.2** |
| 23b | Confirm medicine | v0.1 → **v0.2** |

Overview rebuilt from the latest versions: v0.2 → v0.3 → **v0.4** (27 Nov: 14 screens, with Alerts v0.3 and the new 08c Notices tab). Editable SVG sources of every screen in this folder are in `svg/` (same names as the PNGs, `.svg`); use them for Figma import.

## Loading states (skeleton screens, 22 Nov 2026)
What the screen shows while its data loads, instead of a spinner. App bar, tabs, static labels / buttons and bottom nav stay real; only server data becomes grey shapes. Rules: see `handoff/README.md` → "Loading states".

| # | Screen | Version | Based on |
|---|---|---|---|
| 07s | Home · loading | **v0.1** | 07 |
| 08s | Alerts · loading | v0.1 → **v0.2** (Notices tab) | 08 |


**27 Nov 2026 — Alerts.** Screen 08 now has three tabs (Open, Seen, Notices) to match the app; 08c shows the Notices tab (standard notices, no answer needed). The overview image (v0.4) shows all three.
