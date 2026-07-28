from samlkit import autopost_form


def test_autopost_form_contains_fields_and_action():
    html = autopost_form("https://sp.example.com/acs", "RESP", "RELAY")
    assert 'action="https://sp.example.com/acs"' in html
    assert 'name="SAMLResponse"' in html and 'value="RESP"' in html
    assert 'name="RelayState"' in html and 'value="RELAY"' in html
    assert "document.forms[0].submit()" in html


def test_autopost_form_omits_relaystate_when_none():
    html = autopost_form("https://x/acs", "RESP", None)
    assert 'name="RelayState"' not in html


def test_autopost_form_relaystate_defaults_to_none():
    html = autopost_form("https://x/acs", "RESP")
    assert 'name="RelayState"' not in html


def test_autopost_form_preserves_empty_relaystate():
    # An empty RelayState is still a RelayState — the SP sent one; echo it.
    html = autopost_form("https://x/acs", "RESP", "")
    assert 'name="RelayState"' in html


def test_autopost_form_escapes_values():
    html = autopost_form("https://x/acs", '"><script>', "a&b")
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "a&amp;b" in html


def test_autopost_form_escapes_destination():
    html = autopost_form('https://x/acs?"><script>', "RESP", None)
    assert "<script>" not in html


def test_autopost_form_has_noscript_fallback():
    assert "<noscript>" in autopost_form("https://x/acs", "RESP", None)
