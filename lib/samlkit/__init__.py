"""samlkit — a small, dependency-free SAML 2.0 toolkit.

Encoding/decoding for the HTTP-POST and HTTP-Redirect bindings,
AuthnRequest destination parsing, and the auto-submitting POST form.
"""
from .authn import parse_destination
from .autopost import autopost_form
from .bindings import (
    SAML_ASSERTION,
    SAML_PROTO,
    decode_saml_message,
    decode_saml_request,
    encode_post_binding,
    encode_redirect_binding,
)

__version__ = "1.0.0"

__all__ = [
    "SAML_ASSERTION",
    "SAML_PROTO",
    "autopost_form",
    "decode_saml_message",
    "decode_saml_request",
    "encode_post_binding",
    "encode_redirect_binding",
    "parse_destination",
]
