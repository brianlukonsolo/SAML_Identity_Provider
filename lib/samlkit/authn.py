"""Parsing of inbound SAML AuthnRequests."""
from xml.etree import ElementTree as ET

from .bindings import SAML_ASSERTION, decode_saml_message


def parse_destination(saml_request: str) -> str:
    """Pull the ACS URL from an encoded AuthnRequest, falling back to the Issuer.

    Accepts either binding (plain base64 or base64 + raw DEFLATE).
    Raises ValueError if neither an AssertionConsumerServiceURL attribute nor
    an Issuer element is present, and ET.ParseError on malformed XML.
    """
    xml = decode_saml_message(saml_request)
    root = ET.fromstring(xml)
    acs = root.get("AssertionConsumerServiceURL")
    if acs:
        return acs
    issuer = root.find(f"{{{SAML_ASSERTION}}}Issuer")
    if issuer is not None and issuer.text:
        return issuer.text.strip()
    raise ValueError("no AssertionConsumerServiceURL or Issuer in SAMLRequest")
