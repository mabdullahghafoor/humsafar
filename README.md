# Humsafar

Bi-directional remote intervention and care coordination system for vulnerable individuals (elderly, chronically ill, physically disabled, dementia patients).

**Final Year Project — BSSE**
**Supervisor:** S.M. Khalid Jamal

| Member | Role |
|---|---|
| Muhammad Abdullah Ghafoor | Team Lead — Backend, Database, API, BLE Integration, Architecture |
| Muhammad Talha Khan | Flutter Frontend, API Integration, State Management, FCM |
| Syed Sarim Jawad Zaidi | UI/UX Design (Figma), QA & Test Lead, Documentation, Diagrams, Presentation |

---

## Tech Stack

- **Backend:** FastAPI, PostgreSQL, SQLAlchemy, Alembic, JWT
- **Frontend:** Flutter (Android-only), Riverpod
- **API testing:** Postman
- **Deployment:** Render (backend)
- **Docs:** SRS v1.0, SDS v1.0, Master Development Roadmap (see `/docs/reference`)

---

## Repository Structure

```
humsafar/
├── backend/        # FastAPI application
├── frontend/        # Flutter app (Task 0.4 skeleton; the app is built in Talha's repo and moved here later)
├── assets/          # project assets outside the app code
│   └── brand/       #   logo, app icon, splash icon, brand brief (Sarim)
├── docs/            # all documentation, organized in subfolders (see docs/README.md)
│   ├── api/         #   API contracts (Abdullah)
│   ├── backend/     #   progress, SDS clarifications, running guide (Abdullah)
│   ├── reference/   #   SRS, SDS, Reference Guide, Roadmap, handbooks (Sarim)
│   ├── design/      #   screen designs (Sarim)
│   ├── qa/          #   test cases, and results in one folder per APK build (Sarim)
│   ├── diagrams/    #   architecture/workflow diagrams (Sarim)
│   └── reports/     #   final documents and presentation (Sarim)
└── .github/         # PR template, CODEOWNERS
```

**Docs rule:** no file goes directly in `docs/`; every file belongs in one of its subfolders.

This is a **monorepo**: backend and frontend live together for shared issue tracking, PRs, and easier integration checkpoints (ICPs).

---

## Branching Strategy

- `main` — always deployable. Protected. Only updated via PR from `dev`.
- `dev` — integration branch. All feature branches merge here first.
- `feature/<short-description>` — one branch per task, e.g. `feature/auth-endpoints`, `feature/live-map-screen`.

**Workflow:**
1. Branch off `dev`: `git checkout -b feature/your-task-name dev`
2. Commit + push your branch.
3. Open a PR into `dev`.
4. At each Integration Checkpoint (ICP), `dev` is merged into `main` once the demo-able slice is confirmed working.

---

## Backend Setup (Abdullah)

```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # fill in local DB credentials
uvicorn app.main:app --reload
```

Health check: `GET http://localhost:8000/health` → should return `200`.

## Frontend Setup (Talha)

```bash
cd frontend
flutter pub get
flutter run
```

---

## Design, QA and Documentation (Sarim)

Everything here lives in `docs/` (Sarim's folders) and in Figma. No setup is needed; open the folder README for the full file list.

| What | Where | Used by |
|---|---|---|
| Screen designs (wireframes + hi-fi mockups, style guide, one folder per task) | `docs/design/` and Figma *Humsafar – App Design* (link in `docs/design/README.md`) | Talha builds each screen from its mockup |
| English–Urdu UI text with suggested `.arb` keys | `docs/design/ui_text/` | Talha (localisation, NFR-09) |
| Test cases written ahead of each feature, E2E test plan, and test results sorted by APK build (`results/debug-apk-<version>/`), plus backend and contrast checks | `docs/qa/` | Whole team; Sarim runs them once the screens exist |
| Architecture and workflow diagrams (as built) | `docs/diagrams/` | Documentation and presentation |
| Documentation drift register (where SRS / SDS no longer match the build) | `docs/reports/` | Task 7.6 and the final consistency check (10.1) |
| Locked project documents and member handbooks | `docs/reference/` | Everyone |
| Design handoff for integration: theme tokens, screen → app map, what is not built yet | `docs/design/handoff/` | Talha (theme and screens) |
| Brand v2.0: final logo (SVG), app icon and splash icon | `assets/brand/` | Everyone; Talha takes the app icon and splash icon from here |

**How Sarim works with the team:**
- Designs and test cases are matched to Abdullah's API contracts in `docs/api/` as soon as each one is merged.
- Talha's built screens are checked against the mockups; differences are noted in the team task list.
- Any pull request that touches Sarim's folders asks Sarim for review automatically (`.github/CODEOWNERS`).
- Word sources of the QA and report documents are kept in Google Drive (`Humsafar`); the PDFs are in the repo.

---

## Project Documentation

Full documentation (SRS, SDS, Hardware Selection, Master Roadmap, individual handbooks) is maintained in `/docs/reference` (see `docs/README.md` for the full folder map) and in the team's shared project knowledge base as the single source of truth.

---

## Status

🚧 Active development. **Where we are:** backend Phases 1–7 done, Phase 8 (testing) in progress; the Flutter app is built in Talha's repo and tested on debug APKs; ICP-1 passed, ICP-3 / 4 / 5 being tested on the phones; latest retest on `debug-apk-1.9.8` (10 Dec); the real band connects over Bluetooth but heart rate and SpO2 still do not read (band tests of 8 to 10 Dec); open: incoming calls (F-29), alarm when the phone is locked (F-13), a signed release build; brand v2.0 is in `assets/brand/`. Backend progress: `docs/backend/PROGRESS.md` · designs and coverage: `docs/design/README.md` · QA documents: `docs/qa/README.md`.
