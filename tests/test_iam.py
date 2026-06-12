import pytest
import respx
from httpx import Response

from app.clients.iam import IamClient


@pytest.mark.asyncio
@respx.mock
async def test_iam_token_aksk():
    respx.post("https://iam.myhuaweicloud.com/v3/auth/tokens").mock(
        return_value=Response(201, headers={"X-Subject-Token": "FAKE_TOK"})
    )
    c = IamClient(
        endpoint="https://iam.myhuaweicloud.com",
        ak="AKID",
        sk="SECRET",
        project_name="cn-north-4",
    )
    tok = await c.get_token()
    assert tok == "FAKE_TOK"


@pytest.mark.asyncio
@respx.mock
async def test_iam_token_cached():
    route = respx.post("https://iam.myhuaweicloud.com/v3/auth/tokens").mock(
        return_value=Response(201, headers={"X-Subject-Token": "FAKE_TOK"})
    )
    c = IamClient(
        endpoint="https://iam.myhuaweicloud.com",
        ak="AKID",
        sk="SECRET",
        project_name="cn-north-4",
    )
    await c.get_token()
    await c.get_token()
    assert route.call_count == 1, "second call should use cached token"


@pytest.mark.asyncio
@respx.mock
async def test_iam_force_refresh():
    route = respx.post("https://iam.myhuaweicloud.com/v3/auth/tokens").mock(
        return_value=Response(201, headers={"X-Subject-Token": "FAKE_TOK"})
    )
    c = IamClient(
        endpoint="https://iam.myhuaweicloud.com",
        ak="AKID",
        sk="SECRET",
        project_name="cn-north-4",
    )
    await c.get_token()
    await c.get_token(force=True)
    assert route.call_count == 2
