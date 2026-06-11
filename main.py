import base64
import html
import os
import zlib
from xml.etree import ElementTree as ET

from flask import Flask, request, Response

app = Flask(__name__)

# Where the base64-encoded SAMLResponse lives. Read fresh on every request
# so you can edit the file at runtime without restarting the container.
RESPONSE_FILE = os.environ.get("RESPONSE_FILE", "/config/saml_response.b64")

# If set, always POST the response here and ignore the inbound request's ACS.
ACS_OVERRIDE = os.environ.get("ACS_OVERRIDE", "").strip()

SAML_PROTO = "urn:oasis:names:tc:SAML:2.0:protocol"
SAML_ASSERTION = "urn:oasis:names:tc:SAML:2.0:assertion"


def decode_saml_request(raw: str) -> bytes:
    """Decode a SAMLRequest. Handles HTTP-POST (plain base64) and
    HTTP-Redirect (base64 + raw DEFLATE) bindings.

    Tolerates URL-mangled base64: in a query string a literal '+' decodes to
    a space, and padding is sometimes dropped — restore both before decoding.
    """
    s = raw.strip().replace(" ", "+")
    pad = len(s) % 4
    if pad:
        s += "=" * (4 - pad)
    data = base64.b64decode(s)
    # POST binding: already XML. Redirect binding: raw-deflated.
    if data.lstrip().startswith(b"<"):
        return data
    try:
        return zlib.decompress(data, -15)
    except zlib.error:
        return data


def parse_destination(saml_request: str) -> str:
    """Pull the ACS URL from the AuthnRequest, falling back to the Issuer."""
    xml = decode_saml_request(saml_request)
    root = ET.fromstring(xml)
    acs = root.get("AssertionConsumerServiceURL")
    if acs:
        return acs
    issuer = root.find(f"{{{SAML_ASSERTION}}}Issuer")
    if issuer is not None and issuer.text:
        return issuer.text.strip()
    raise ValueError("no AssertionConsumerServiceURL or Issuer in SAMLRequest")


def read_saml_response() -> str:
    with open(RESPONSE_FILE, "r", encoding="utf-8") as fh:
        return fh.read().strip()


def autopost_form(destination: str, saml_response: str, relay_state: str) -> str:
    fields = [("SAMLResponse", saml_response)]
    if relay_state is not None:
        fields.append(("RelayState", relay_state))
    inputs = "\n".join(
        f'    <input type="hidden" name="{html.escape(n)}" '
        f'value="{html.escape(v)}"/>'
        for n, v in fields
    )
    return f"""<!DOCTYPE html>
<html>
<body onload="document.forms[0].submit()">
  <form method="POST" action="{html.escape(destination)}">
{inputs}
    <noscript><button type="submit">Continue</button></noscript>
  </form>
</body>
</html>"""


@app.route("/sso", methods=["GET", "POST"])
def sso():
    params = request.values
    saml_request = params.get("SAMLRequest", "")
    relay_state = params.get("RelayState")

    if ACS_OVERRIDE:
        destination = ACS_OVERRIDE
    else:
        if not saml_request:
            return Response(
                "No ACS_OVERRIDE set and no SAMLRequest provided to parse.",
                status=400,
            )
        try:
            destination = parse_destination(saml_request)
        except (ValueError, ET.ParseError, base64.binascii.Error) as exc:
            return Response(f"Could not determine destination: {exc}", status=400)

    try:
        saml_response = read_saml_response()
    except FileNotFoundError:
        return Response(
            f"SAMLResponse file not found at {RESPONSE_FILE}.", status=500
        )
    if not saml_response:
        return Response(f"SAMLResponse file {RESPONSE_FILE} is empty.", status=500)

    body = autopost_form(destination, saml_response, relay_state)
    return Response(body, mimetype="text/html")


@app.route("/healthz")
def healthz():
    return Response("ok", mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
