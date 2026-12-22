from unittest.mock import patch
import brisa, ssl
from thinqconnect.thinq_api import ThinQAPIException
bridge = brisa.Bridge()
for exc, expected in [(ThinQAPIException("1103","secret",{}),"LG 1103"),
                      (ThinQAPIException("1305","secret",{}),"LG 1305"),
                      (ssl.SSLError("secret"), "TLS"), (TimeoutError(), "REDE 01"),
                      (ImportError(), "APP 01"), (OSError(), "REDE 02")]:
    with patch("brisa.request",side_effect=exc):
        result = bridge.connect("secret")
        assert result["error"].startswith(expected) and "secret" not in str(result)
        assert not bridge._token
with patch("brisa.request",return_value=[("1","Sala")]):
    assert bridge.connect(" Bearer teste ") == ["Sala"]
    assert bridge._token == "teste"
    bridge.logout()
assert "error" in bridge.connect("teste teste")
