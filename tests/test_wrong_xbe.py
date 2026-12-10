import hashlib

import pytest

from tools import recomp, symbols
from tools.pipeline import XBE_SHA1


@pytest.mark.parametrize("script", [symbols, recomp])
def test_script_refuses_a_foreign_xbe_before_running_anything(script, tmp_path, monkeypatch):
    fake = tmp_path / "default.xbe"
    fake.write_bytes(b"XBEH" + bytes(4096))
    calls = []
    monkeypatch.setattr(script, "XBE", fake)
    monkeypatch.setattr(script, "run_tool", lambda *args: calls.append(args))
    with pytest.raises(SystemExit) as error:
        script.main()
    assert XBE_SHA1 in str(error.value)
    assert hashlib.sha1(fake.read_bytes()).hexdigest() in str(error.value)
    assert calls == []
