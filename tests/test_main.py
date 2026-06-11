import base64
import zlib

import pytest

import main


# ---------- helpers ----------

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
    '<saml:Issuer>https://issuer.example.com/meta</saml:Issuer>'
    '</samlp:AuthnRequest>'
)

AUTHN_BARE = (
    '<samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" '
    'ID="_req3" Version="2.0" IssueInstant="2026-06-10T12:00:00Z"/>'
)


def b64_post(xml: str) -> str:
    """POST binding: plain base64 of the XML (no compression)."""
    return base64.b64encode(xml.encode()).decode()


def b64_redirect(xml: str) -> str:
    """Redirect binding: base64 of raw-DEFLATEd XML."""
    comp = zlib.compressobj(9, zlib.DEFLATED, -15)
    deflated = comp.compress(xml.encode()) + comp.flush()
    return base64.b64encode(deflated).decode()


@pytest.fixture
def client(tmp_path, monkeypatch):
    resp_file = tmp_path / "saml_response.b64"
    resp_file.write_text("BASE64RESPONSE", encoding="utf-8")
    monkeypatch.setattr(main, "RESPONSE_FILE", str(resp_file))
    monkeypatch.setattr(main, "ACS_OVERRIDE", "")
    main.app.config.update(TESTING=True)
    return main.app.test_client()


# ---------- decode_saml_request ----------

def test_decode_post_binding_plain_base64():
    assert main.decode_saml_request(b64_post(AUTHN_WITH_ACS)).startswith(b"<")


def test_decode_redirect_binding_deflated():
    out = main.decode_saml_request(b64_redirect(AUTHN_WITH_ACS))
    assert out.startswith(b"<")
    assert b"AuthnRequest" in out


def test_decode_handles_leading_whitespace():
    xml = "   " + AUTHN_BARE
    assert main.decode_saml_request(b64_post(xml)).lstrip().startswith(b"<")


def test_decode_tolerates_plus_decoded_as_space():
    # In a URL query string '+' becomes ' '; the decoder must restore it.
    mangled = b64_post(AUTHN_WITH_ACS).replace("+", " ")
    out = main.decode_saml_request(mangled)
    assert b"AuthnRequest" in out


def test_decode_tolerates_missing_padding():
    stripped = b64_post(AUTHN_WITH_ACS).rstrip("=")
    out = main.decode_saml_request(stripped)
    assert b"AuthnRequest" in out


# ---------- parse_destination ----------

def test_parse_destination_prefers_acs_url():
    assert main.parse_destination(b64_post(AUTHN_WITH_ACS)) == "https://sp.example.com/acs"


def test_parse_destination_falls_back_to_issuer():
    assert main.parse_destination(b64_post(AUTHN_NO_ACS)) == "https://issuer.example.com/meta"


def test_parse_destination_works_for_redirect_binding():
    assert main.parse_destination(b64_redirect(AUTHN_WITH_ACS)) == "https://sp.example.com/acs"


def test_parse_destination_raises_without_acs_or_issuer():
    with pytest.raises(ValueError):
        main.parse_destination(b64_post(AUTHN_BARE))


# ---------- autopost_form ----------

def test_autopost_form_contains_fields_and_action():
    html = main.autopost_form("https://sp.example.com/acs", "RESP", "RELAY")
    assert 'action="https://sp.example.com/acs"' in html
    assert 'name="SAMLResponse"' in html and 'value="RESP"' in html
    assert 'name="RelayState"' in html and 'value="RELAY"' in html
    assert "document.forms[0].submit()" in html


def test_autopost_form_omits_relaystate_when_none():
    html = main.autopost_form("https://x/acs", "RESP", None)
    assert 'name="RelayState"' not in html


def test_autopost_form_escapes_values():
    html = main.autopost_form("https://x/acs", '"><script>', "a&b")
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "a&amp;b" in html


# ---------- /sso endpoint ----------

def test_sso_post_binding_returns_autopost_to_parsed_acs(client):
    r = client.post("/sso", data={"SAMLRequest": b64_post(AUTHN_WITH_ACS), "RelayState": "rs1"})
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert 'action="https://sp.example.com/acs"' in body
    assert 'value="BASE64RESPONSE"' in body
    assert 'value="rs1"' in body


def test_sso_echoes_relaystate(client):
    r = client.post("/sso", data={"SAMLRequest": b64_post(AUTHN_WITH_ACS), "RelayState": "echo-me"})
    assert 'value="echo-me"' in r.get_data(as_text=True)


def test_sso_get_binding(client):
    r = client.get("/sso", query_string={"SAMLRequest": b64_post(AUTHN_WITH_ACS), "RelayState": "g"})
    assert r.status_code == 200
    assert 'name="SAMLResponse"' in r.get_data(as_text=True)


def test_sso_no_request_no_override_returns_400(client):
    r = client.post("/sso", data={"RelayState": "rs"})
    assert r.status_code == 400


def test_sso_override_ignores_request(client, monkeypatch):
    monkeypatch.setattr(main, "ACS_OVERRIDE", "https://forced.example.com/acs")
    r = client.post("/sso", data={"RelayState": "rs"})
    assert r.status_code == 200
    assert 'action="https://forced.example.com/acs"' in r.get_data(as_text=True)


def test_sso_invalid_saml_request_returns_400(client):
    r = client.post("/sso", data={"SAMLRequest": "!!!not-base64!!!"})
    assert r.status_code == 400


def test_sso_missing_response_file_returns_500(client, monkeypatch):
    monkeypatch.setattr(main, "RESPONSE_FILE", "/nonexistent/saml_response.b64")
    r = client.post("/sso", data={"SAMLRequest": b64_post(AUTHN_WITH_ACS)})
    assert r.status_code == 500


def test_sso_empty_response_file_returns_500(client, tmp_path, monkeypatch):
    empty = tmp_path / "empty.b64"
    empty.write_text("   ", encoding="utf-8")
    monkeypatch.setattr(main, "RESPONSE_FILE", str(empty))
    r = client.post("/sso", data={"SAMLRequest": b64_post(AUTHN_WITH_ACS)})
    assert r.status_code == 500


def test_sso_reads_response_file_fresh_each_request(client, monkeypatch, tmp_path):
    f = tmp_path / "live.b64"
    f.write_text("FIRST", encoding="utf-8")
    monkeypatch.setattr(main, "RESPONSE_FILE", str(f))
    r1 = client.post("/sso", data={"SAMLRequest": b64_post(AUTHN_WITH_ACS)})
    assert 'value="FIRST"' in r1.get_data(as_text=True)
    f.write_text("SECOND", encoding="utf-8")
    r2 = client.post("/sso", data={"SAMLRequest": b64_post(AUTHN_WITH_ACS)})
    assert 'value="SECOND"' in r2.get_data(as_text=True)


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.get_data(as_text=True) == "ok"
