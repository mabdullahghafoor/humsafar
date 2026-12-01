# Change password (SEC-07, updated by SEC-06)

`POST /auth/change-password` lets a signed-in person (Guardian or Dependent) set a new password.

## Request

Header: `Authorization: Bearer <access_token>`

```json
{ "current_password": "the password now", "new_password": "the new password" }
```

The new password follows the same rules as registration:
- at least 8 characters, at most 72 bytes;
- not a common password (for example `12345678` or `password`);
- different from the current password.

## Answers

| Status | `error.code` | When | What the app should do |
|---|---|---|---|
| 200 | none | Done. Body has `changed` and **a new token pair** (see below) | **Save the new `access_token` and `refresh_token` in place of the old ones**, show "Password changed". |
| 403 | `WRONG_PASSWORD` | The current password is wrong | Show the message under the "current password" field. **Do not sign the person out** (this is 403 on purpose, not 401). |
| 422 | `PASSWORD_UNCHANGED` | The new password equals the current one | Show the message under the "new password" field. |
| 422 | `VALIDATION_ERROR` | The new password breaks a rule | `error.details.fields[0].field` is `new_password` and `message` says which rule (too short, too long, too common). Show it under the "new password" field. |
| 429 | `TOO_MANY_REQUESTS` | 8 wrong current passwords in 5 minutes (the same lock as login) | Show "Too many attempts, try again in a few minutes". `Retry-After` and `details.retry_after_s` hold the seconds. |
| 401 | `NOT_AUTHENTICATED` / `TOKEN_*` | No token, or a bad, expired or revoked one | Normal session handling (refresh, or sign in again). |

Success body:

```json
{ "changed": true, "access_token": "...", "refresh_token": "...", "token_type": "bearer", "expires_in": 900 }
```

All errors use the standard envelope: `{ "error": { "code", "message", "details" } }`.

## What changes for the app (SEC-06)

- A password change **signs the person out on every other phone**. Their old tokens now get **401 `TOKEN_REVOKED`**.
- The phone that changed the password **must replace its stored tokens with the new pair from the answer**. Its old tokens are dead as well.
- The old answer `{ "changed": true }` still works for any code that only reads `changed`; the token fields are extra.
- A forgotten password is a different feature (reset by e-mail or SMS). It is not built; it is a known limitation (N-19).

## Example

```
POST /auth/change-password
{ "current_password": "correct-horse-9", "new_password": "purple-Walrus-42" }

200 { "changed": true, "access_token": "...", "refresh_token": "...", "token_type": "bearer", "expires_in": 900 }
```
