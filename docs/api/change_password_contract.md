# Change password (SEC-07)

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
| 200 | none (body `{"changed": true}`) | Done | Show "Password changed". Keep the person signed in. |
| 403 | `WRONG_PASSWORD` | The current password is wrong | Show the message under the "current password" field. **Do not sign the person out** (this is 403 on purpose, not 401). |
| 422 | `PASSWORD_UNCHANGED` | The new password equals the current one | Show the message under the "new password" field. |
| 422 | `VALIDATION_ERROR` | The new password breaks a rule | `error.details.fields[0].field` is `new_password` and `message` says which rule (too short, too long, too common). Show it under the "new password" field. |
| 429 | `TOO_MANY_REQUESTS` | 8 wrong current passwords in 5 minutes (the same lock as login) | Show "Too many attempts, try again in a few minutes". `Retry-After` and `details.retry_after_s` hold the seconds. |
| 401 | `NOT_AUTHENTICATED` / `TOKEN_*` | No token, or a bad or expired one | Normal session handling (refresh, or sign in again). |

All errors use the standard envelope: `{ "error": { "code", "message", "details" } }`.

## What does NOT change

- The access and refresh tokens are **not** replaced. The phone that changed the password stays signed in with the tokens it already has.
- **Known limitation:** tokens are stateless, so the person's other phones also stay signed in until their tokens expire (access token about 15 minutes, refresh token 7 days). Signing every other phone out needs a database change and a token check on the server. It is planned together with the logout fix (SEC-06).
- A forgotten password is a different feature (reset by e-mail or SMS). It is not built; it is a known limitation.

## Example

```
POST /auth/change-password
{ "current_password": "correct-horse-9", "new_password": "purple-Walrus-42" }

200 { "changed": true }
```
