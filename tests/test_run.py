import sys
import types


def test_run_polls_without_wrapping_event_loop(monkeypatch):
    """run_polling owns its event loop; wrapping it in asyncio.run crashed every stop
    ("Cannot close a running event loop", exit 1). The wake-up message goes via post_init."""
    config = types.ModuleType("config")
    config.bot_token, config.id_a, config.username, config.log_level = "t", [1], ["u"], "INFO"
    monkeypatch.setitem(sys.modules, "config", config)
    import telegrambot

    calls = {}

    class FakeApp:
        def add_handler(self, h):
            calls.setdefault("handlers", []).append(h)

        def run_polling(self):
            calls["polled"] = True

    class FakeBuilder:
        def token(self, t):
            calls["token"] = t
            return self

        def post_init(self, cb):
            calls["post_init"] = cb
            return self

        def build(self):
            return FakeApp()

    monkeypatch.setattr(telegrambot, "ApplicationBuilder", FakeBuilder)
    monkeypatch.setattr(telegrambot, "bot_token", "t")
    monkeypatch.setattr(telegrambot.registry, "discover", lambda d: {})
    bot = telegrambot.TelegramBot()
    assert bot.run() is None  # plain call, no coroutine
    assert calls["polled"] and calls["token"] == "t"
    assert calls["post_init"] == bot.startup_message
    assert len(calls["handlers"]) == 2
