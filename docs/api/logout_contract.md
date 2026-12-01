# Logout (SEC-06)

`POST /auth/logout` signs the person out **on every phone**.

## Request

Header: `Authorization: Bearer <access_token>`. No body.

## Answers

| Status | `error.code` | When | What the app should do |
|---|---|---|---|
| 200 | none (body `{"logged_out": true}`) | Done | Delete the stored access and refresh tokens and go to the login screen. |
| 401 | `TOKEN_EXPIRED` | The access token is old | Use the refresh token first, then call logout again. If the refresh also fails, just delete the tokens and go to login. |
| 401 | `TOKEN_REVOKED` | The person was already signed out (another phone logged out, or the password was changed) | Treat as signed out: delete the tokens and go to login. |
| 401 | `NOT_AUTHENTICATED` / `TOKEN_INVALID` | No token, or a bad one | Same: delete the tokens and go to login. |

## What it does on the server

- Every user has a `token_version` number. Every token carries it (claim `tv`).
- Logout raises the number by one. Every older access and refresh token is then refused with **401 `TOKEN_REVOKED`**, on every phone.
- A new sign-in gets tokens with the new number and works normally.
- The app must always delete its stored tokens after calling logout, even if the call fails (for example no internet).

## Important for the app

- **TOKEN_REVOKED is a new 401 code.** Any 401 that is not `TOKEN_EXPIRED` already means "go to login"; the refresh token will fail the same way, so there is nothing to retry.
- Logout is "sign out everywhere", not "this phone only". A person who is signed in on two phones is signed out on both.
- Tokens that were issued before this feature keep working until they expire or the person logs out or changes the password (they count as number 0).
