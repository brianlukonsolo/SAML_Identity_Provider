import base64
import os
import sys
from xml.etree import ElementTree as ET

from flask import Flask, request, Response

# Make the bundled standalone library importable without installation.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))

from samlkit import autopost_form, parse_destination  # noqa: E402

app = Flask(__name__)

# Where the base64-encoded SAMLResponse lives. Read fresh on every request
# so you can edit the file at runtime without restarting the container.
RESPONSE_FILE = os.environ.get("RESPONSE_FILE", "/config/saml_response.b64")

# If set, always POST the response here and ignore the inbound request's ACS.
ACS_OVERRIDE = os.environ.get("ACS_OVERRIDE", "").strip()


def read_saml_response() -> str:
    with open(RESPONSE_FILE, "r", encoding="utf-8") as fh:
        return fh.read().strip()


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
