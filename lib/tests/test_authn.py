import pytest

from samlkit import SAML_ASSERTION, SAML_PROTO, encode_post_binding, encode_redirect_binding, parse_destination

AUTHN_WITH_ACS = (
    '<samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" '
    'xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion" ID="_req1" '
    'Version="2.0" IssueInstant="2026-06-10T12:00:00Z" '
    'AssertionConsumerServiceURL="https://sp.example.com/acs">'
    '<saml:Issuer>https://sp.example.com/metadata</saml:Issuer>'
    '</samlp:AuthnRequest>'
)

AUTHN_NO_ACS = (
    '<samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" '
    'xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion" ID="_req2" '
    'Version="2.0" IssueInstant="2026-06-10T12:00:00Z">'
    '<saml:Issuer>  https://issuer.example.com/meta  </saml:Issuer>'
    '</samlp:AuthnRequest>'
)

AUTHN_BARE = (
    '<samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" '
    'ID="_req3" Version="2.0" IssueInstant="2026-06-10T12:00:00Z"/>'
)


def test_namespace_constants():
    assert SAML_PROTO == "urn:oasis:names:tc:SAML:2.0:protocol"
    assert SAML_ASSERTION == "urn:oasis:names:tc:SAML:2.0:assertion"


def test_parse_destination_prefers_acs_url():
    assert parse_destination(encode_post_binding(AUTHN_WITH_ACS)) == "https://sp.example.com/acs"


def test_parse_destination_falls_back_to_issuer_and_strips_whitespace():
    assert parse_destination(encode_post_binding(AUTHN_NO_ACS)) == "https://issuer.example.com/meta"


def test_parse_destination_works_for_redirect_binding():
    assert parse_destination(encode_redirect_binding(AUTHN_WITH_ACS)) == "https://sp.example.com/acs"


def test_parse_destination_raises_without_acs_or_issuer():
    with pytest.raises(ValueError):
        parse_destination(encode_post_binding(AUTHN_BARE))


def test_parse_destination_raises_on_malformed_xml():
    from xml.etree.ElementTree import ParseError

    with pytest.raises(ParseError):
        parse_destination(encode_post_binding("<not-closed"))
