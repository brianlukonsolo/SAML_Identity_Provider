# samlkit

A small, **dependency-free** SAML 2.0 toolkit extracted from the SAML Identity Provider project. Pure standard library — no Flask, no lxml, no runtime dependencies — so it can be dropped into any project.

## What's in it

| Function | Purpose |
|----------|---------|
| `decode_saml_message(raw)` | Decode a base64 SAML message from **either** binding (HTTP-POST plain base64, or HTTP-Redirect base64 + raw DEFLATE) back to XML bytes. Tolerates URL-mangled base64 (`+` → space, stripped padding). |
| `decode_saml_request(raw)` | Backwards-compatible alias of `decode_saml_message`. |
| `encode_post_binding(xml)` | Encode XML for the HTTP-POST binding (plain base64). |
| `encode_redirect_binding(xml)` | Encode XML for the HTTP-Redirect binding (raw DEFLATE + base64). |
| `parse_destination(saml_request)` | Pull the ACS URL from an encoded AuthnRequest, falling back to the `Issuer` element. Raises `ValueError` if neither is present. |
| `autopost_form(destination, saml_response, relay_state=None)` | Build the self-submitting HTML form that POSTs a `SAMLResponse` (+ optional `RelayState`) to the ACS. All values HTML-escaped. |
| `SAML_PROTO`, `SAML_ASSERTION` | The SAML 2.0 protocol / assertion namespace URIs. |

## Using it in another project

**Option A — copy the folder.** Copy this `lib` folder anywhere and add it to your path:

```python
import sys
sys.path.insert(0, "path/to/lib")
from samlkit import parse_destination, autopost_form
```

**Option B — pip install it.** The folder is a proper package:

```bash
pip install path/to/lib
```

## Running the tests

```bash
python -m pytest tests -q     # from inside the lib folder
python -m pytest lib/tests -q # from the project root
```

The tests are self-contained (`tests/conftest.py` puts the package on the path), so they run wherever the folder lives.
