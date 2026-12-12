# UI text — English and Urdu (v0.10)

**Owner:** Sarim · **For:** Talha's Task 7.4 (full Urdu, NFR-09) and every screen built before it.

`Humsafar_UI_Text_EN_UR_v0.10.xlsx` lists the fixed text of all high-fidelity screens (1.12, 2.8, 3.9, 4.9, 5.9 v0.2, 6.11 with 18c–18e v0.2, and the coverage screens 07b, 16, 30, 30b, 31, 32 with Home 20 v0.2) — 659 lines, one row per string, with:

| Column | Meaning |
|---|---|
| Key | Suggested localisation key (`area.name`), usable as the Flutter `.arb` key |
| Screen(s) | Mockup screen numbers where it appears |
| English / Urdu | The text; `{name}`, `{time}`, `{n}` … are filled in by the app and must stay in both |
| Note | Context for the translator or developer |
| Check / Better Urdu | Sarim's review (OK / Change + correction) |

Sample data on the mockups (names, times, medicine names, numbers) is not included.

Draft rules: simple polite Urdu (آپ form); Primary / Secondary kept as پرائمری / سیکنڈری; SMS, PDF, Wi-Fi, PIN, QR in English letters; arrows right-to-left. **Decided (9 Nov 2026):** the big red button says **مدد** (help).

v0.3 (21 Oct 2026): 64 new lines for the coverage screens and the dose-due button on Home 20 v0.2.
v0.4 (21 Oct 2026): Panic 21b v0.2 (5-minute SMS note, one shared Seen status); vitals and band v0.3 (numbers only, °C, Band not sending 26c, no steps); directory v0.2 (types, near you, Sample label, PKR units). 558 lines.
v0.5 (21 Oct 2026): visit requests and Activity log matched to the 6.2 contract (18c, 18d v0.2, new 18e): statuses Pending / Confirmed / Completed / Cancelled, roles, filters. 578 lines.
v0.6 (22 Oct 2026): camera 19–19d, 29, 29b (6.3 / 6.4), Analytics 16 and Summary reports 16b (7.1 / 7.2), Close my account 30b and Close Dependent 30c with the closed-account sign-in messages (6.7), Audit log 31 (6.6). 626 lines.
v0.7 (9 Nov 2026): Urdu decisions after the app check (below): Guardian = سرپرست, Dependent = زیرِ نگہداشت فرد, Emergency = ایمرجنسی, Panic = مدد, Wellness check = خیریت کی جانچ; the 32 safety lines set to the final Urdu.
v0.8 (9 Nov 2026): the other 48 differing lines decided too (review list v0.3); Fasting = نہار منہ (the app said روزہ, the religious fast).
v0.9 (2 Dec 2026): 33 new lines for Change password (30d, 30e), the Change password row in Settings (30 v0.3), the Log out confirmations (30f Guardian, 32b Dependent) and the signed-out notice on Log in (02b), matched to `docs/api/change_password_contract.md` and `logout_contract.md` (SEC-07, SEC-06). **The Urdu of these 33 lines is a draft: it still needs the usual check** (Check column). 659 lines.
v0.10 (2 Dec 2026): the Urdu of the 33 new lines is final (checked by Sarim, marked OK in the Check column). Two lines changed: `changepw.banner_sub` (now "یہ فون لاگ اِن رہے گا۔", same word as the Stay logged in button) and `changepw.err_long` (no "bytes"; asks for a shorter password). 659 lines.

## Urdu wording check, app vs. sheet (30 Oct 2026)

`Humsafar_Urdu_Review_List_v0.3.xlsx` compares the Urdu in the app (`app_en.arb` / `app_ur.arb` on Talha's `main`, `5d1b3a2`) with this sheet, matched by English text. Of 597 app strings, 102 have the same Urdu, **80 differ** (32 of them on safety screens: Panic / HOLD, alarm, wellness check, alerts, emergency contact, calls) and 415 are not in the sheet. 458 sheet lines are not in the app (mostly design-only or worded differently).

The main pattern: the app uses English words in Urdu letters (گارڈین، ڈیپینڈنٹ، ایمرجنسی، ویلنیس چیک) where the sheet uses plain Urdu (سرپرست، زیرِ نگہداشت فرد، ہنگامی، خیریت). Yellow cells are for the reviewer; tab 1 asks Keep app / Use sheet / Other per line, safety rows first. After the review Talha updates `app_ur.arb` and the sheet goes to v0.7.

**Decisions (9 Nov 2026, review list v0.3).** Three words for the whole app: **Guardian = سرپرست**, **Dependent = زیرِ نگہداشت فرد**, **Emergency = ایمرجنسی** (everyday word, not ہنگامی); plus **Panic = مدد** and **Wellness check = خیریت کی جانچ**. All 32 safety lines are decided (tab 1, Decision / Final Urdu). **For Talha:** tab **0 For Talha (v0.8)** lists the final Urdu for all 80 differing `app_ur.arb` keys; apply the three words everywhere in `app_ur.arb`, not only in those rows.

## Privacy Policy and Terms (23 Nov 2026, v0.3 on 30 Nov)

`Humsafar_Privacy_and_Terms_v0.3.pdf` (draft, English and Urdu): the line under the Create account button, "By creating an account you agree to the Privacy Policy and Terms.", with two links, plus the text of the two pages they open (designs 03, 03b, 03c in `../1.12_identity_access/`). v0.2 changed "registering" to "creating an account" to match the button. v0.3 (30 Nov) fills in the contact email (the project address) and the photo wording (Abdullah, 25 Nov), both now the same as in the app. Not legal advice; supervisor read needed. No open items in the text.
