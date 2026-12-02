import os
import stat
from core.commands import read_description, discover, resolve, route_text, Command


def _write_script(path, body, executable=True):
    with open(path, "w") as f:
        f.write(body)
    if executable:
        os.chmod(path, 0o755)


def test_read_description_parses_second_line(tmp_path):
    p = tmp_path / "foo"
    _write_script(p, "#!/bin/bash\n# description: Does a thing\necho hi\n")
    assert read_description(str(p)) == "Does a thing"


def test_read_description_missing_returns_empty(tmp_path):
    p = tmp_path / "foo"
    _write_script(p, "#!/bin/bash\necho hi\n")
    assert read_description(str(p)) == ""


def test_discover_finds_executables_only(tmp_path):
    _write_script(tmp_path / "run_me", "#!/bin/bash\necho a\n")
    _write_script(tmp_path / "not_exec", "#!/bin/bash\necho b\n", executable=False)
    cmds = discover(str(tmp_path))
    assert "run_me" in cmds
    assert "not_exec" not in cmds


def test_resolve_splits_name_and_args(tmp_path):
    _write_script(tmp_path / "restart", "#!/bin/bash\necho x\n")
    cmds = discover(str(tmp_path))
    cmd, args = resolve("restart router now", cmds)
    assert isinstance(cmd, Command)
    assert cmd.name == "restart"
    assert args == ["router", "now"]


def test_resolve_unknown_returns_none(tmp_path):
    cmds = discover(str(tmp_path))
    assert resolve("nope", cmds) is None


def test_discover_follows_symlinks(tmp_path):
    mod = tmp_path / "modules" / "m"
    mod.mkdir(parents=True)
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    _write_script(mod / "system", "#!/bin/bash\n# description: sys\necho a\n")
    (scripts / "system").symlink_to("../modules/m/system")
    (scripts / "dangling").symlink_to("../modules/m/nope")
    cmds = discover(str(scripts))
    assert set(cmds) == {"system"}
    assert cmds["system"].description == "sys"


def test_discover_missing_dir_is_empty(tmp_path):
    assert discover(str(tmp_path / "nope")) == {}


def test_resolve_strips_one_leading_slash(tmp_path):
    _write_script(tmp_path / "help", "#!/bin/bash\necho x\n")
    cmds = discover(str(tmp_path))
    cmd, args = resolve("/help", cmds)
    assert cmd.name == "help" and args == []
    assert resolve("//help", cmds) is None


def test_resolve_strips_bot_mention(tmp_path):
    _write_script(tmp_path / "tunnel", "#!/bin/bash\necho x\n")
    cmds = discover(str(tmp_path))
    cmd, args = resolve("/tunnel@SomeBot ssh 5", cmds)
    assert cmd.name == "tunnel" and args == ["ssh", "5"]
    assert resolve("/", cmds) is None


def test_resolve_keeps_password_word(tmp_path):
    _write_script(tmp_path / "PASSWORD:", "#!/bin/bash\necho x\n")
    cmds = discover(str(tmp_path))
    cmd, args = resolve("PASSWORD: x1", cmds)
    assert cmd.name == "PASSWORD:" and args == ["x1"]


def test_route_text_url_only_when_url_installed(tmp_path):
    cmds = discover(str(tmp_path))
    assert route_text("https://a.b/c", cmds) == "https://a.b/c"
    _write_script(tmp_path / "url", "#!/bin/bash\necho x\n")
    cmds = discover(str(tmp_path))
    assert route_text("https://a.b/c", cmds) == "url https://a.b/c"
    assert route_text("system disk", cmds) == "system disk"
