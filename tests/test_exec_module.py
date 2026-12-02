import os
import stat
import string
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_loader = SourceFileLoader("exec_module", str(ROOT / "modules/exec/exec"))
execmod = module_from_spec(spec_from_loader("exec_module", _loader))
_loader.exec_module(execmod)

CONF = "[smtp]\nserver = s\nport = 587\nuser = u\npassword = p\nto = t\n"


def _sd(tmp_path, conf=True):
    if conf:
        (tmp_path / "exec.conf").write_text(CONF)
    return tmp_path


def _request(sd, cmd="echo hi"):
    sent = []
    out = execmod.request(cmd, sd, send=lambda cfg, body: sent.append(body))
    return out, sent


def test_password_charset_and_length():
    pw = execmod.generate_password(20)
    assert len(pw) == 20 and all(c in string.ascii_letters + string.digits for c in pw)


def test_request_stores_private_state_and_emails_password_line(tmp_path):
    sd = _sd(tmp_path)
    out, sent = _request(sd)
    pw_file, _, cmd_file = execmod.files(sd)
    assert "password has been sent" in out.lower()
    assert sent == [f"PASSWORD: {pw_file.read_text()}"]
    assert cmd_file.read_text() == "echo hi"
    assert stat.S_IMODE(os.stat(pw_file).st_mode) == 0o600


def test_request_without_conf_says_so(tmp_path):
    out, sent = _request(_sd(tmp_path, conf=False))
    assert out.startswith("exec: no SMTP settings") and sent == []


def test_request_email_failure_clears_state(tmp_path):
    sd = _sd(tmp_path)
    def boom(cfg, body):
        raise OSError("down")
    out = execmod.request("ls", sd, send=boom)
    assert "could not send" in out and not execmod.files(sd)[0].exists()


def test_wrong_password_counts_down_then_expires(tmp_path):
    sd = _sd(tmp_path)
    _request(sd)
    assert "2 attempts left" in execmod.verify("nope", sd)
    assert "1 attempts left" in execmod.verify("nope", sd)
    assert "expired" in execmod.verify("nope", sd).lower()
    assert not execmod.files(sd)[0].exists()


def test_right_password_runs_once(tmp_path):
    sd = _sd(tmp_path)
    _request(sd, "echo hi")
    pw = execmod.files(sd)[0].read_text()
    ran = []
    out = execmod.verify(pw, sd, run=lambda c: ran.append(c) or "hi")
    assert ran == ["echo hi"] and out.endswith("hi")
    assert "expired" in execmod.verify(pw, sd).lower()


def test_password_command_name_dispatches_to_verify(tmp_path, monkeypatch):
    monkeypatch.setenv("TELEGRAMBOT_STATE_DIR", str(tmp_path))
    assert "expired" in execmod.main(["/x/scripts/PASSWORD:", "abc"]).lower()
    assert execmod.main(["/x/scripts/exec"]) == "Usage: exec <shell command>"


def test_password_symlink_points_at_exec():
    link = ROOT / "modules/exec/PASSWORD:"
    assert link.is_symlink() and os.readlink(link) == "exec"
