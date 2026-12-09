# NawStore Locket Backend — API

Base URL: `https://naw-locket-photobooth.onrender.com`

All responses set `Cache-Control: no-store`. Errors use
`{"error":{"code":"<code>","message":"..."}}`. Source photos are never stored;
generated images are random-named and expire (`IMAGE_TTL_SECONDS`, default 900s).

## Authentication
If `APP_ACCESS_TOKEN` is set, send `Authorization: Bearer <token>` on
`/v1/images/*` and `/v1/diagnostics/*`. The module's AI client sends it
automatically. This token ships inside the public client, so it is a gate, not a
secret; the real protections are the server-side provider credentials (Cloudflare token / Gemini key), the Locket-only
image host allowlist, size/time limits and rate limiting.

---

### `GET /health`
```json
{"ok":true,"service":"nawstore-locket","configured":true,
 "compositionConfigured":true,"model":"gemini-2.5-flash-image","authRequired":true}
```
`configured` = a generative AI provider is ready; `providers` lists them in try order (`cloudflare` first, then `gemini`). `compositionConfigured` = frames/Photobooth ready (always true if Pillow is installed).

### `POST /v1/images/edit`  — AI effect
Request:
```json
{"imageUrl":"https://firebasestorage.googleapis.com/.../photo.jpg","prompt":"Turn into a watercolor painting"}
```
- `imageUrl` must be HTTPS on an allowlisted Locket host.
- Backend downloads it, applies a free local filter when `effectId` has one, otherwise sends it + prompt to Cloudflare Workers AI, then Gemini, returns a new image.

Response `200`:
```json
{"outputUrl":"https://naw-locket-photobooth.onrender.com/images/<48hex>.png","expiresInSeconds":900}
```

### `POST /v1/images/compose` — frame / Photobooth
Request (one source photo, reused across slots):
```json
{"presetId":"photobooth_4cut","imageUrl":"https://firebasestorage.googleapis.com/.../p.jpg"}
```
Request (four distinct photos for a 4-slot preset):
```json
{"presetId":"photobooth_4cut","imageUrls":["...","...","...","..."]}
```
Response `200`:
```json
{"outputUrl":"https://.../images/<48hex>.png","expiresInSeconds":900,"sourceImageCount":1,"slotCount":4}
```
`sourceImageCount` is the real number of input photos; a single source filling 4
slots is reported honestly (`sourceImageCount:1, slotCount:4`), not as 4 captures.

### `GET /images/{name}`
Serves a generated image until it expires, then `404 image_not_found`.

### `GET /v1/diagnostics/models` (auth)
Lists Gemini models the configured key can see, to confirm which image model to
use. Values (keys) are never returned — names only.

---

## Error codes (HTTP status)
| code | status | meaning |
| --- | --- | --- |
| `unauthorized` | 401 | missing/wrong app token |
| `invalid_content_type` | 415 | not `application/json` |
| `invalid_json` | 400 | body is not valid JSON |
| `invalid_input` | 400 | missing/invalid fields |
| `request_too_large` | 413 | body over 32 KiB |
| `unknown_preset` | 400 | preset not in catalog |
| `unsafe_image_url` / `unsafe_image_host` | 400 | image URL/host not allowlisted or not public |
| `image_dns_failed` | 400 | image host did not resolve |
| `image_download_failed` | 502 | could not fetch the source photo |
| `unsupported_image` / `invalid_image` | 415 | not PNG/JPEG/WebP |
| `not_configured` | 503 | no AI provider configured |
| `provider_unavailable` | 502 | AI provider timeout/unreachable |
| `provider_rate_limited` | 429 | all AI providers out of quota |
| `generation_blocked` | 422 | AI provider safety/moderation block |
| `provider_rejected_request` | 502 | AI provider rejected (credentials/model) |
| `invalid_provider_response` / `invalid_generated_image` | 502 | bad provider output |
| `backend_busy` / `backend_rate_limited` | 429 | local concurrency / per-minute limit |
| `internal_error` | 500 | unexpected failure |
