# 🔐 SAML Identity Provider (Canned Response Relay)

> A dead-simple, fully containerized **SAML 2.0 IDP simulator**. It accepts an `AuthnRequest` via **HTTP-POST binding**, then auto-submits **your own pre-built base64 `SAMLResponse`** back to the Service Provider. No XML generation, no signing logic — *you* supply the response, it does the plumbing. 🚀

---

## ✨ Features

- 📨 **POST-binding in, POST-binding out** — true SAML HTTP-POST round trip.
- 🧩 **Bring your own response** — paste a pre-signed base64 `SAMLResponse`; the app never touches the XML.
- 🔁 **Live edits, no restart** — the response file is re-read on *every* request.
- 🎯 **Smart destination** — uses `ACS_OVERRIDE` if set, otherwise parses the ACS URL (then `Issuer`) from the inbound request.
- 🪪 **RelayState echo** — whatever the SP sends comes right back.
- 🐳 **100% containerized** — no scripts on the host. Ever.
- ✅ **37 unit tests** — robust and CI-friendly.
- 📚 **Reusable core** — all SAML/XML plumbing lives in [`lib/`](lib/) as the standalone `samlkit` package.

---

## 🗂️ Project Layout

| File | Purpose |
|------|---------|
| 🐍 [`main.py`](main.py) | The Flask IDP app (`/sso`, `/healthz`) — thin HTTP layer over `samlkit` |
| 📚 [`lib/`](lib/) | **`samlkit`** — standalone, dependency-free SAML toolkit (bindings codec, AuthnRequest parsing, autopost form). Reusable in any project: copy the folder or `pip install ./lib`. See [`lib/README.md`](lib/README.md). |
| 🧪 [`lib/tests/`](lib/tests/) | samlkit unit tests (26 tests, self-contained) |
| 📦 [`Dockerfile`](Dockerfile) | Slim Python image, served by gunicorn |
| 🧱 [`docker-compose.yml`](docker-compose.yml) | App service + test service |
| 📄 [`config/saml_response.b64`](config/saml_response.b64) | 👈 **Your base64 SAMLResponse goes here** |
| 🧪 [`tests/test_main.py`](tests/test_main.py) | Flask endpoint tests (11 tests) |
| 📮 [`SAML_IDP.postman_collection.json`](SAML_IDP.postman_collection.json) | Ready-to-import Postman tests |
| 🌙 [`SAML_IDP.insomnia_collection.json`](SAML_IDP.insomnia_collection.json) | Ready-to-import Insomnia tests |
| 📋 [`requirements.txt`](requirements.txt) / [`requirements-dev.txt`](requirements-dev.txt) | Runtime / dev dependencies |

---

## ⚡ Quick Start

```bash
# 1️⃣  Drop your base64 SAMLResponse into the config file
#     (overwrite the placeholder in config/saml_response.b64)

# 2️⃣  Build & run
docker compose up --build

# 3️⃣  Point your SP's IDP SSO URL at:
#     http://localhost:8080/sso
```

That's it. 🎉 Edit `config/saml_response.b64` anytime — the next request picks it up automatically.

---

## ⚙️ Configuration

All config is via environment variables in [`docker-compose.yml`](docker-compose.yml):

| 🔧 Variable | Default | What it does |
|-------------|---------|--------------|
| `RESPONSE_FILE` | `/config/saml_response.b64` | Path to your base64 `SAMLResponse` (read fresh per request) |
| `ACS_OVERRIDE` | `""` (empty) | If set, **always** POST here. If empty, parse the destination from the inbound `SAMLRequest`. |
| `PORT` | `8080` | Listen port (dev server only) |

> 💡 **Destination logic:** `ACS_OVERRIDE` ➡️ else `AssertionConsumerServiceURL` from the request ➡️ else the `Issuer`.

---

## 🔄 How It Works

```
┌─────────┐   1. POST AuthnRequest (SAMLRequest + RelayState)   ┌──────────────┐
│   SP    │ ─────────────────────────────────────────────────▶ │   THIS IDP   │
│         │                                                     │   /sso       │
│         │   2. Auto-submit HTML form (SAMLResponse +          │              │
│         │      echoed RelayState) ──▶ ACS URL                 │              │
│         │ ◀───────────────────────────────────────────────── │              │
└─────────┘                                                     └──────────────┘
```

1. 📥 SP form-POSTs the `SAMLRequest` (base64 XML, POST binding).
2. 🧭 IDP decides the destination (override / ACS / Issuer).
3. 📄 IDP reads your base64 `SAMLResponse` from the mounted file.
4. 📤 IDP returns a self-submitting HTML form that POSTs `SAMLResponse` + `RelayState` to the ACS.

---

## 🧪 Testing

### 🐳 In a container (no host deps)

```bash
docker compose run --rm tests
```

### 💻 Locally

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

### 📮 With Postman or 🌙 Insomnia

Import [`SAML_IDP.postman_collection.json`](SAML_IDP.postman_collection.json) **or** [`SAML_IDP.insomnia_collection.json`](SAML_IDP.insomnia_collection.json) and run the collection. Both ship with the same requests and a ready-to-use sample `SAMLRequest`:

- 💚 **Health check** — `GET /healthz`
- 📨 **SSO POST binding** — destination parsed from the request
- 🌐 **SSO GET binding** — query-param variant
- 🚧 **SSO without SAMLRequest** — verifies the 400 (or 200 when `ACS_OVERRIDE` is set)

---

## 🩺 Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` / `POST` | `/sso` | The SSO endpoint — accepts `SAMLRequest` + `RelayState` |
| `GET` | `/healthz` | Liveness check — returns `ok` |

---

## ⚠️ Notes & Gotchas

- 🔏 **Signatures:** Your SP validates signatures — so paste a **pre-signed** base64 response. The app neither signs nor strips anything; the signed XML rides inside `SAMLResponse`.
- 📐 **Encoding:** For POST binding, `SAMLResponse` must be `base64(raw XML)` — **not** deflated.
- 🧪 **Sample response is unsigned:** the bundled [`config/saml_response.b64`](config/saml_response.b64) is a structural demo for `jane.doe@example.com`. Replace it with your real signed response before testing against a strict SP.
- 🛡️ **Input safety:** Malformed base64 returns a clean `400`, not a crash.

---

Made for fast, friction-free SAML POST-binding testing. 🧰💙

curl --fail-with-body -sS 'http://localhost:8080/generate?format=xml' -H 'Content-Type: application/json' --data-raw '{"profile":"adfs","issuer":"http://adfs.example.test/adfs/services/trust","audience":"https://sp.example.test/metadata","acs_url":"https://sp.example.test/acs","in_response_to":"_request123","name_id":"alice@example.test","sign_assertion":true,"sign_response":false,"ds_prefix":true,"attributes":[{"name":"urn:example:email","values":["alice@example.test"]},{"name":"urn:example:roles","values":["Reader","Editor"]}]}'

curl --fail-with-body -sS 'http://localhost:8080/generate?format=xml' -H 'Content-Type: application/json' --data-raw '{"profile":"dual","issuer":"https://idp.example.test/metadata","audience":"https://sp.example.test/metadata","acs_url":"https://sp.example.test/acs","in_response_to":"_request123","name_id":"alice@example.test","sign_assertion":true,"sign_response":true,"ds_prefix":true,"inclusive_namespaces":{"signed_info":["saml","samlp","xs","xsi"],"reference":["saml","samlp","xs","xsi"]},"attributes":[{"name":"urn:example:roles","values":["Admin","Developer"]},{"name":"urn:example:active","type":"boolean","values":[true]},{"name":"urn:example:level","type":"integer","values":[7]}]}'