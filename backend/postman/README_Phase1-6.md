# Humsafar API - Phase 1-6 Postman collection

File: `Humsafar_API_Phase1-6.postman_collection.json` (1,501 assertions, folders 1 to 30).
The two older collections in this folder (`Humsafar_API.postman_collection.json`, `Humsafar_API_Phase1.postman_collection.json`) are unchanged.

## Run it with the Postman CLI (newman)

Needs Node.js. The only environment variable is `base_url`; the collection creates its own test accounts and tokens while it runs. There is no environment file in the repo and the collection holds no tokens or keys.

1. Make a small environment file outside the repo (PowerShell):

```powershell
'{"name":"hosted","values":[{"key":"base_url","value":"https://humsafar-api-s851.onrender.com","enabled":true}]}' | Set-Content $env:TEMP\hosted.env.json
```

2. Run (from `backend/postman`):

```powershell
npx --yes newman run Humsafar_API_Phase1-6.postman_collection.json -e $env:TEMP\hosted.env.json --delay-request 200 --reporters cli --reporter-cli-no-banner > $env:TEMP\newman_out.txt 2>&1
```

3. Read the totals and the failed tests:

```powershell
Select-String -Path $env:TEMP\newman_out.txt -Pattern "assertions|total run duration" | ForEach-Object { $_.Line.Trim() }
Select-String -Path $env:TEMP\newman_out.txt -Pattern 'inside "' | ForEach-Object { $_.Line.Trim() }
```

A full run takes about 17 to 18 minutes.

## Expected result on the live server (18 to 19 Dec 2026)

1,501 assertions, 8 failed, all known:

- 2 - KYC / 6. Confirm correct OTP (2 assertions): the confirm call returns 400 on the live server. The mock code 123456 exists, so this is a test issue to look at, not a missing feature.
- 19 - Medical vault / 30. Primary makes a doctor link: the link is returned as a full address, not a short path.
- 22 - Healthcare directory / 15, 24, 25, 26, 27: the live directory holds real Karachi-only data (Drift Register D-52).

## Do not use the Postman app runner for the full collection

In the desktop app, copies of variables saved in the collection's Variables tab hide the fresh values saved in the environment, which gives stale-token failures (401 TOKEN_EXPIRED, 403 on the camera folder). Keep the collection's Variables tab free of run variables, or use the CLI as above.
