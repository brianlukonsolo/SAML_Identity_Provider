"""SAML 2.0 message encoding/decoding for the HTTP-POST and HTTP-Redirect bindings."""
import base64
import zlib

SAML_PROTO = "urn:oasis:names:tc:SAML:2.0:protocol"
SAML_ASSERTION = "urn:oasis:names:tc:SAML:2.0:assertion"


def _to_bytes(xml) -> bytes:
    return xml if isinstance(xml, bytes) else xml.encode("utf-8")


def encode_post_binding(xml) -> str:
    """Encode XML for the HTTP-POST binding: plain base64, no compression."""
    return base64.b64encode(_to_bytes(xml)).decode("ascii")


def encode_redirect_binding(xml) -> str:
    """Encode XML for the HTTP-Redirect binding: raw DEFLATE, then base64."""
    comp = zlib.compressobj(9, zlib.DEFLATED, -15)
    deflated = comp.compress(_to_bytes(xml)) + comp.flush()
    return base64.b64encode(deflated).decode("ascii")


def decode_saml_message(raw: str) -> bytes:
    """Decode a SAML message from either binding back to XML bytes.

    Handles HTTP-POST (plain base64) and HTTP-Redirect (base64 + raw DEFLATE).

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


# Backwards-compatible name used by the original IDP app.
decode_saml_request = decode_saml_message
