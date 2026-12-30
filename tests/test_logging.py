import asyncio
import logging
import sys
import types
from types import SimpleNamespace


def test_httpx_request_lines_stay_out_of_the_log(monkeypatch):
    """httpx logs every request URL at INFO, and Telegram URLs carry the bot token."""
    # config.py is deployed by Ansible and holds the real token; never in the repo.
    config = types.ModuleType("config")
    config.bot_token, config.id_a, config.username, config.log_level = "test", 1, "test", "INFO"
    monkeypatch.setitem(sys.modules, "config", config)

    import telegrambot  # noqa: F401  (configures logging at import time)

    # The logger's own level, not the effective one: pytest's log capture changes the root.
    assert logging.getLogger("httpx").level >= logging.WARNING


def test_only_the_first_word_of_a_message_is_logged(monkeypatch, caplog):
    """The rest can be private, and it is logged before anybody checks who wrote it."""
    config = types.ModuleType("config")
    config.bot_token, config.id_a, config.username, config.log_level = "test", 1, "test", "INFO"
    monkeypatch.setitem(sys.modules, "config", config)
    from telegrambot import TelegramBot

    async def reply_text(text):
        pass
    bot = SimpleNamespace(auth=SimpleNamespace(is_authorised=lambda *a: False))
    message = SimpleNamespace(from_user=SimpleNamespace(id=1, username="x", is_bot=False), text="mail find secret words\nmore", reply_text=reply_text)
    with caplog.at_level(logging.INFO):
        asyncio.run(TelegramBot.handle_message(bot, SimpleNamespace(effective_message=message), None))
        message.text = "  "
        asyncio.run(TelegramBot.handle_message(bot, SimpleNamespace(effective_message=message), None))
    assert "Got command: mail" in caplog.text and "secret" not in caplog.text and "find" not in caplog.text
