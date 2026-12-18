---
name: botify-oauth-app
description: >
  Build an app, a website, a backend or a CLI that signs its users in with their Botify
  account (OAuth 2.1 with PKCE) and reads their Botify data: their projects, then any
  Botify Agents tool. Use whenever the user wants to "connect to Botify", "log in with
  Botify", get a Botify OAuth token, register an OAuth client with Botify, list a user's
  Botify projects from code, or call api.botify.com or agents.botify.com on behalf of
  other users. Not for scripts that only use the developer's own API token.
---

# Build an app on Botify

Botify is a standard OAuth 2.1 provider. An app sends the user to Botify to sign in,
gets an access token for that user, and calls the Botify REST APIs with it as
`Authorization: Bearer <token>`. The token carries that user's permissions, no more.

A script only its author runs does not need OAuth: it sends the author's Botify API token
in the same header.

## Endpoints (production)

Read them from `https://app.botify.com/.well-known/oauth-authorization-server`
(RFC 8414) rather than hardcoding them.

| What | URL |
| --- | --- |
| Authorization | `https://app.botify.com/oauth/authorize` |
| Token | `https://app.botify.com/oauth/token/` |
| Registration (RFC 7591) | `https://app.botify.com/oauth/register/` |
| Revocation | `https://app.botify.com/oauth/revoke/` |
| Botify API | `https://api.botify.com` |
| Botify Agents API (tools) | `https://agents.botify.com` |

The token, registration and revocation URLs end with `/`; the authorization URL does not.

## Flow

1. **Register once**, by hand or at deploy time, and give the app the returned
   `client_id` (the example reads `BOTIFY_CLIENT_ID`):

   ```bash
   curl -X POST https://app.botify.com/oauth/register/ \
     -H "Content-Type: application/json" \
     -d '{
       "client_name": "My Botify app",
       "redirect_uris": ["http://localhost:8000/callback"],
       "grant_types": ["authorization_code", "refresh_token"],
       "response_types": ["code"],
       "token_endpoint_auth_method": "none"
     }'
   ```

   `"none"` (a public client, protected by PKCE) works for every kind of app. A server
   that wants a client secret too registers with `"client_secret_basic"` and sends
   `client_id:client_secret` as HTTP Basic auth on the token calls.
   The `redirect_uri` sent later must be one of `redirect_uris`, exactly.
2. **Sign in.** Redirect to `/oauth/authorize` with `response_type=code`, `client_id`,
   `redirect_uri`, `scope=read_write`, a random `state`, and
   `code_challenge` = BASE64URL(SHA256(verifier)) with `code_challenge_method=S256`.
   PKCE S256 is mandatory; it is the only grant offered.
3. **Get the token.** The callback receives `code` and `state`, or `error` when the user
   refused. Check `state`, then `POST /oauth/token/` (form-encoded)
   `grant_type=authorization_code`, `code`, `redirect_uri`, `client_id`, `code_verifier`.
   The answer holds `access_token`, `refresh_token` and `expires_in` (seconds).
4. **Refresh** before `expires_in` runs out, or on a `401`/`403`, with
   `grant_type=refresh_token`, `refresh_token`, `client_id`; keep the new
   `refresh_token` if one is returned. **Revoke** on log-out: `POST /oauth/revoke/`
   (form-encoded) `token=<refresh_token>`, `token_type_hint=refresh_token`, `client_id`.

Scope: `read_write`, for MCP clients too. The same token works on api.botify.com
and on every agents.botify.com tool.

## Read the user's data

1. `GET https://api.botify.com/v1/authentication/profile` → read `username`.
2. `GET https://api.botify.com/v1/users/{username}/projects?fields=slug,name,organization`
   → a JSON list of every project, not paginated. For each entry, the project slug is `slug` and the organization slug
   is `organization.slug`.
3. Call any tool with those slugs:
   `POST https://agents.botify.com/{organization}/{project}/{tool}/process` with JSON
   `{"item": {...}, "config": {...}}`. List the tools and their schemas from
   `GET https://agents.botify.com/agents`; the full request modes (batch, async) are on
   https://agents.botify.com/guides/api.

## Complete example

`references/fastapi_app.py`: a FastAPI app with `/login`, `/callback` and `/projects`.
Start from it rather than writing the flow from scratch.

## Before shipping

- Register the production HTTPS `redirect_uri` next to the local one.
- New PKCE verifier and `state` per sign-in; reject a callback whose `state` differs.
- Keep tokens server-side, never in logs; the example's session cookie is signed, not
  encrypted.
- On `401`/`403`, refresh the token or send the user to sign in again.

The human-readable walkthrough is https://agents.botify.com/guides/app.
