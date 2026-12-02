"""Command discovery and routing. A command is an executable file."""
import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

_DESCRIPTION_PREFIX = "# description:"
_URL_RE = re.compile(r"^\s*https?://", re.IGNORECASE)


@dataclass
class Command:
    name: str
    path: str
    description: str


def read_description(path: str) -> str:
    """Return the text after `# description:` on line 2, or empty string."""
    try:
        with open(path, "r", errors="replace") as f:
            f.readline()              # shebang
            second = f.readline().strip()
    except OSError:
        return ""
    if second.startswith(_DESCRIPTION_PREFIX):
        return second[len(_DESCRIPTION_PREFIX):].strip()
    return ""


def discover(directory: str) -> Dict[str, Command]:
    """Every executable file (or symlink to one) in directory is a command."""
    commands: Dict[str, Command] = {}
    if not os.path.isdir(directory):
        return commands
    for name in sorted(os.listdir(directory)):
        path = os.path.join(directory, name)
        if os.path.isfile(path) and os.access(path, os.X_OK):
            commands[name] = Command(name, path, read_description(path))
    return commands


def route_text(text: str, commands: Dict[str, Command]) -> str:
    """A pasted link becomes `url <link>`, but only when a `url` command is installed."""
    if "url" in commands and _URL_RE.match(text):
        return f"url {text.strip()}"
    return text


def resolve(text: str, commands: Dict[str, Command]) -> Optional[Tuple[Command, List[str]]]:
    """First word = command; one leading `/` and a trailing `@botname` are ignored."""
    parts = text.strip().split()
    if not parts:
        return None
    name = parts[0]
    if name.startswith("/"):
        name = name[1:].split("@", 1)[0]
    cmd = commands.get(name)
    if cmd is None:
        return None
    return cmd, parts[1:]
