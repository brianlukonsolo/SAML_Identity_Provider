"""Endpoint tests for the Flask IDP app.

Unit tests for the SAML/XML plumbing (bindings, AuthnRequest parsing,
autopost form) live with the standalone library in lib/tests/.
"""
import pytest

import main
from samlkit import encode_post_binding


AUTHN_WITH_ACS = (
    '<samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" '
    'xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion" ID="_req1" '
    'Version="2.0" IssueInstant="2026-06-10T12:00:00Z" '
    'AssertionConsumerServiceURL="https://sp.example.com/acs">'
    '<saml:Issuer>https://sp.example.com/metadata</saml:Issuer>'
    '</samlp:AuthnRequest>'
)


@pytest.fixture
def client(tmp_path, monkeypatch):
    resp_file = tmp_path / "saml_response.b64"
    resp_file.write_text("BASE64RESPONSE", encoding="utf-8")
    monkeypatch.setattr(main, "RESPONSE_FILE", str(resp_file))
    monkeypatch.setattr(main, "ACS_OVERRIDE", "")
    main.app.config.update(TESTING=True)
    return main.app.test_client()


def test_sso_post_binding_returns_autopost_to_parsed_acs(client):
    r = client.post("/sso", data={"SAMLRequest": encode_post_binding(AUTHN_WITH_ACS), "RelayState": "rs1"})
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert 'action="https://sp.example.com/acs"' in body
    assert 'value="BASE64RESPONSE"' in body
    assert 'value="rs1"' in body


def test_sso_echoes_relaystate(client):
    r = client.post("/sso", data={"SAMLRequest": encode_post_binding(AUTHN_WITH_ACS), "RelayState": "echo-me"})
    assert 'value="echo-me"' in r.get_data(as_text=True)


def test_sso_get_binding(client):
    r = client.get("/sso", query_string={"SAMLRequest": encode_post_binding(AUTHN_WITH_ACS), "RelayState": "g"})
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


def test_sso_malformed_xml_returns_400(client):
    r = client.post("/sso", data={"SAMLRequest": encode_post_binding("<not-closed")})
    assert r.status_code == 400


def test_sso_missing_response_file_returns_500(client, monkeypatch):
    monkeypatch.setattr(main, "RESPONSE_FILE", "/nonexistent/saml_response.b64")
    r = client.post("/sso", data={"SAMLRequest": encode_post_binding(AUTHN_WITH_ACS)})
    assert r.status_code == 500


def test_sso_empty_response_file_returns_500(client, tmp_path, monkeypatch):
    empty = tmp_path / "empty.b64"
    empty.write_text("   ", encoding="utf-8")
    monkeypatch.setattr(main, "RESPONSE_FILE", str(empty))
    r = client.post("/sso", data={"SAMLRequest": encode_post_binding(AUTHN_WITH_ACS)})
    assert r.status_code == 500


def test_sso_reads_response_file_fresh_each_request(client, monkeypatch, tmp_path):
    f = tmp_path / "live.b64"
    f.write_text("FIRST", encoding="utf-8")
    monkeypatch.setattr(main, "RESPONSE_FILE", str(f))
    r1 = client.post("/sso", data={"SAMLRequest": encode_post_binding(AUTHN_WITH_ACS)})
    assert 'value="FIRST"' in r1.get_data(as_text=True)
    f.write_text("SECOND", encoding="utf-8")
    r2 = client.post("/sso", data={"SAMLRequest": encode_post_binding(AUTHN_WITH_ACS)})
    assert 'value="SECOND"' in r2.get_data(as_text=True)


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.get_data(as_text=True) == "ok"
