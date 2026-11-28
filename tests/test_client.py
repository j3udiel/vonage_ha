import asyncio
import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat

path = Path(__file__).parents[1] / "custom_components/vonage_ha/client.py"
spec = importlib.util.spec_from_file_location("client_under_test", path)
client_module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = client_module
spec.loader.exec_module(client_module)
Client, Error = client_module.VonageVoiceClient, client_module.VonageError
CALL_ID = "11111111-1111-4111-8111-111111111111"


class Reply:
    def __init__(self, status=201, body=None, error=None):
        self.status = status
        self.body = body if body is not None else {"uuid": CALL_ID, "status": "started"}
        self.error = error

    async def __aenter__(self):
        if self.error:
            raise self.error
        return self

    async def __aexit__(self, *_):
        pass

    async def json(self, **_):
        if isinstance(self.body, Exception):
            raise self.body
        return self.body


@pytest.fixture
def private_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def client(private_key):
    pem = private_key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
    session = MagicMock()
    session.request.return_value = Reply()
    return Client(session, "test-application", pem, "447700900001")


def test_jwt_fresh_unique_five_minutes(client, private_key):
    first, second = client._jwt(), client._jwt()
    claims = jwt.decode(first, private_key.public_key(), algorithms=["RS256"])
    assert claims["exp"] - claims["iat"] == 300
    assert claims["application_id"] == "test-application"
    assert first != second


def test_old_numeric_voice_is_style(client):
    talk = client.build_payload("+447700900002", "Mensaje", "es-ES", voice="1")["ncco"][0]
    assert talk == {"action": "talk", "text": "Mensaje", "language": "es-ES", "style": 1}


def test_existing_alarm_voice_kept(client):
    talk = client.build_payload(
        "447700900002", "Mensaje", "es-ES", voice="1", style=6, premium=True
    )["ncco"][0]
    assert talk["style"] == 6 and talk["premium"] is True and "voiceName" not in talk


@pytest.mark.asyncio
async def test_accepted_is_not_completed(client):
    result = await client.call("447700900002", "Mensaje", "es-ES", style=1)
    assert result.status == "started"
    assert result.uuid == CALL_ID
    assert client._session.request.call_count == 1
    method, url = client._session.request.call_args.args
    assert method == "POST" and url == "https://api.nexmo.com/v1/calls"
    assert client._session.request.call_args.kwargs["allow_redirects"] is False


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [302, 400, 401, 403, 429, 500, 503])
async def test_http_error_never_success_or_retry(client, status, caplog):
    client._session.request.return_value = Reply(status, {"detail": "SECRET 447700900002"})
    with pytest.raises(Error) as exc:
        await client.call("447700900002", "Mensaje", "es-ES")
    assert exc.value.http_status == status
    assert exc.value.uncertain == (status >= 500)
    assert "SECRET" not in str(exc.value) + caplog.text
    assert "447700900002" not in str(exc.value) + caplog.text
    assert client._session.request.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "body", [{}, [], ValueError("SECRET"), {"uuid": CALL_ID, "status": "SECRET"}]
)
async def test_invalid_success_result_is_unknown(client, body):
    client._session.request.return_value = Reply(201, body)
    with pytest.raises(Error) as exc:
        await client.call("447700900002", "Mensaje", "es-ES")
    assert exc.value.uncertain is True
    assert "SECRET" not in str(exc.value)
    assert client._session.request.call_count == 1


@pytest.mark.asyncio
async def test_timeout_no_retry(client):
    client._session.request.return_value = Reply(error=asyncio.TimeoutError())
    with pytest.raises(Error) as exc:
        await client.call("447700900002", "Mensaje", "es-ES")
    assert exc.value.uncertain
    assert client._session.request.call_count == 1


@pytest.mark.asyncio
async def test_read_final_status(client):
    client._session.request.return_value = Reply(
        200, {"uuid": CALL_ID, "status": "completed", "to": "SECRET"}
    )
    result = await client.get_call(CALL_ID)
    assert result.status == "completed"
    assert "SECRET" not in str(result)
    assert client._session.request.call_args.args[0] == "GET"


@pytest.mark.asyncio
async def test_check_does_not_call(client):
    client._session.request.return_value = Reply(200, {"_embedded": {"calls": []}})
    result = await client.check_connection()
    assert result["call_created"] is False
    assert client._session.request.call_args.args[0] == "GET"


@pytest.mark.asyncio
async def test_bad_inputs_never_reach_network(client):
    for number, text, style in [
        ("bad", "Mensaje", 1),
        ("447700900002", "", 1),
        ("447700900002", "Mensaje", -1),
    ]:
        with pytest.raises(Error):
            await client.call(number, text, "es-ES", style=style)
    client._session.request.assert_not_called()
