"""Self-submitting HTML form for the SAML HTTP-POST binding."""
import html


def autopost_form(destination: str, saml_response: str, relay_state: str = None) -> str:
    """Build an auto-submitting HTML page that POSTs the SAMLResponse to the ACS.

    RelayState is included only when it is not None — an empty string is a
    RelayState the SP sent and must be echoed back.
    All values are HTML-escaped.
    """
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
