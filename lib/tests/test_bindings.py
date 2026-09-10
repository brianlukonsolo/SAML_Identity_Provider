import base64
import zlib

import pytest

from samlkit import (
    decode_saml_message,
    decode_saml_request,
    encode_post_binding,
    encode_redirect_binding,
)

XML = (
    '<samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" '
    'ID="_r1" Version="2.0" IssueInstant="2026-06-10T12:00:00Z"/>'
)


# ---------- encode_post_binding ----------

def test_encode_post_binding_is_plain_base64_of_xml():
    encoded = encode_post_binding(XML)
    assert base64.b64decode(encoded) == XML.encode()


def test_encode_post_binding_accepts_bytes():
    assert encode_post_binding(XML.encode()) == encode_post_binding(XML)


# ---------- encode_redirect_binding ----------

def test_encode_redirect_binding_is_base64_of_raw_deflate():
    encoded = encode_redirect_binding(XML)
    inflated = zlib.decompress(base64.b64decode(encoded), -15)
    assert inflated == XML.encode()


def test_encode_redirect_binding_accepts_bytes():
    assert encode_redirect_binding(XML.encode()) == encode_redirect_binding(XML)


# ---------- decode_saml_message ----------

def test_decode_post_binding_roundtrip():
    assert decode_saml_message(encode_post_binding(XML)) == XML.encode()


def test_decode_redirect_binding_roundtrip():
    assert decode_saml_message(encode_redirect_binding(XML)) == XML.encode()


def test_decode_handles_xml_with_leading_whitespace():
    padded_xml = "   " + XML
    out = decode_saml_message(encode_post_binding(padded_xml))
    assert out.lstrip().startswith(b"<")


def test_decode_tolerates_plus_decoded_as_space():
    # In a URL query string a literal '+' arrives as ' '; restore it.
    mangled = encode_post_binding(XML).replace("+", " ")
    assert b"AuthnRequest" in decode_saml_message(mangled)


def test_decode_tolerates_missing_padding():
    stripped = encode_post_binding(XML).rstrip("=")
    assert b"AuthnRequest" in decode_saml_message(stripped)


def test_decode_tolerates_surrounding_whitespace_in_b64():
    assert b"AuthnRequest" in decode_saml_message("  " + encode_post_binding(XML) + "\n")


def test_decode_invalid_base64_raises():
    with pytest.raises(base64.binascii.Error):
        decode_saml_message("!!!not-base64!!!")


def test_decode_non_deflate_non_xml_payload_returned_as_is():
    # Valid base64 of bytes that are neither XML nor DEFLATE: returned raw.
    blob = base64.b64encode(b"\x01\x02\x03\x04").decode()
    assert decode_saml_message(blob) == b"\x01\x02\x03\x04"


def test_decode_saml_request_is_backwards_compatible_alias():
    assert decode_saml_request(encode_post_binding(XML)) == XML.encode()
