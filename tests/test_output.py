import pytest
from core.output import sanitise, chunk, send_output, empty_reply
from tests.conftest import FakeMessage


def test_sanitise_strips_control_chars_but_keeps_newline_tab():
    assert sanitise("a\x00b\tc\nd") == "ab\tc\nd"


def test_chunk_splits_long_text():
    text = "\n".join(f"line{i}" for i in range(2000))
    parts = chunk(text, max_len=100)
    assert len(parts) > 1
    assert all(len(p) <= 100 for p in parts)


def test_chunk_empty_returns_placeholder():
    assert chunk("") == ["(no output)"]


async def test_send_output_replies_in_chunks():
    msg = FakeMessage()
    await send_output(msg, "hello", max_len=100)
    assert msg.replies == ["hello"]


def test_empty_reply_says_so_plainly():
    assert empty_reply("tunnel") == "tunnel: done, no output"
