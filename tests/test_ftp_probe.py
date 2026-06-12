import pytest

from app.plugins.ftp_probe import FtpProbe


@pytest.mark.asyncio
async def test_ftp_probe_offline():
    """连不上时 collect 应抛 ConnectionError / OSError / TimeoutError."""
    p = FtpProbe(host="127.0.0.1", port=1, username="x", password="x", timeout=0.5)
    with pytest.raises((ConnectionError, OSError, TimeoutError)):
        await p.collect()


@pytest.mark.asyncio
async def test_ftp_probe_disabled_when_no_host(monkeypatch):
    """未配 host 时 collect 应返回 disabled 状态而非报错."""
    monkeypatch.delenv("FTP_PROBE_HOST", raising=False)
    p = FtpProbe(host="", port=21, username="", password="")
    r = await p.collect()
    assert r["status"] == "disabled"
