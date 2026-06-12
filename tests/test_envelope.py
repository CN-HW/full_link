from app.envelope import ApiEnvelope, degraded, error, ok


def test_ok_envelope():
    env = ok({"a": 1})
    assert env.data == {"a": 1}
    assert env.stale is False
    assert env.degraded is False
    assert env.error is None

def test_degraded_envelope():
    env = degraded({"a": 1}, reason="real api 500")
    assert env.data == {"a": 1}
    assert env.degraded is True
    assert env.error == "real api 500"

def test_error_envelope():
    env = error("not found", code="ENOENT")
    assert env.data is None
    assert env.error == "not found"
    assert env.error_code == "ENOENT"

def test_stale_flag():
    env = ApiEnvelope(data={}, stale=True)
    assert env.stale is True
