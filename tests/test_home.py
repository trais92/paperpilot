"""Startseite: Kacheln, Unterseiten, Rückweg, Beenden und Verdrahtung in der CLI (ADR 0013)."""

import imaplib
import urllib.parse

import pytest
from fakes import post_form, request

from paperpilot_ops import cli
from paperpilot_ops.classify import RuleClassifier
from paperpilot_ops.credentials import EnvCredentialStore
from paperpilot_ops.web import HomeSession, ReviewSession, SetupSession, serve
from paperpilot_ops.web.home import StartError, Tile
from paperpilot_ops.web.page import FormError, UnknownAction
from paperpilot_ops.web.server import SECURITY_HEADERS

TOKEN = "start-token"


class FakePage:
    """Kleinste `LocalPage`: eine Aktion `done`, die die Seite abschließt."""

    def __init__(self, token, name="fake"):
        self.token = token
        self.name = name
        self.done = False
        self.forms = []

    @property
    def finished(self):
        return self.done

    def page(self):
        return f"<!doctype html><html><body><main><h1>{self.name}</h1></main></body></html>"

    def submit(self, action, form):
        if action != "done":
            raise UnknownAction(action)
        self.forms.append(form)
        self.done = True


def _home(**kwargs):
    tiles = (Tile("a", "Seite A", "Text A", "A öffnen", primary=True), Tile("b", "Seite B", "Text B", "B öffnen"))
    factories = {"a": lambda t: FakePage(t, "Seite A"), "b": lambda t: FakePage(t, "Seite B")}
    return HomeSession(token=TOKEN, tiles=tiles, factories=kwargs.pop("factories", factories), **kwargs)


def _form(**extra):
    return {"token": TOKEN, **extra}


# -- HomeSession (ohne HTTP) ------------------------------------------------------------------------


def test_home_page_lists_tiles_status_and_no_script():
    home = _home(status=lambda: [("Postfach fehlt", False), ("Schlüssel <da>", True)], version="9.9")
    page = home.page()
    assert "Seite A" in page and "A öffnen" in page and 'action="/start/b"' in page
    assert "○ Postfach fehlt" in page and "✓ Schlüssel &lt;da&gt;" in page and "Version 9.9" in page
    assert "<script" not in page and TOKEN in page
    assert not home.finished


def test_tile_opens_subpage_with_same_token_and_back_link():
    home = _home()
    home.submit("start/a", _form())
    assert isinstance(home.current, FakePage) and home.current.token == TOKEN
    page = home.page()
    assert "<h1>Seite A</h1>" in page and "Zur Startseite" in page and 'action="/start/home"' in page


def test_forms_without_prefix_go_to_subpage():
    home = _home()
    home.submit("start/b", _form())
    home.submit("done", _form(x="1"))
    assert home.current.finished and home.current.forms == [_form(x="1")]
    assert not home.finished  # die Startseite läuft weiter


def test_back_to_home_drops_subpage():
    home = _home()
    home.submit("start/a", _form())
    home.submit("start/home", _form())
    assert home.current is None and "A öffnen" in home.page()


def test_quit_finishes():
    home = _home()
    home.submit("start/a", _form())
    home.submit("start/quit", _form())
    assert home.finished and home.current is None and "beendet" in home.page()
    with pytest.raises(FormError):
        home.submit("start/a", _form())


def test_wrong_token_and_unknown_actions():
    home = _home()
    with pytest.raises(FormError):
        home.submit("start/a", {"token": "falsch"})
    with pytest.raises(UnknownAction):
        home.submit("start/unbekannt", _form())
    with pytest.raises(UnknownAction):
        home.submit("done", _form())  # keine Unterseite offen
    assert home.current is None


def test_start_error_is_shown_as_notice_and_cleared():
    def not_ready(token):
        raise StartError("Postfach <noch> nicht eingerichtet.")

    home = _home(factories={"a": not_ready, "b": lambda t: FakePage(t)})
    home.submit("start/a", _form())
    assert home.current is None and "Postfach &lt;noch&gt; nicht eingerichtet." in home.page()
    home.submit("start/b", _form())
    home.submit("start/home", _form())
    assert "nicht eingerichtet" not in home.page()


def test_follow_up_opens_next_page_after_finish():
    home = _home(follow_up=lambda page: "b" if page.name == "Seite A" else None)
    home.submit("start/a", _form())
    home.submit("done", _form())
    assert home.current.name == "Seite B" and not home.current.finished


def test_tiles_need_factories():
    with pytest.raises(ValueError):
        HomeSession(token=TOKEN, tiles=(Tile("x", "X", "", "X"),), factories={})
    with pytest.raises(ValueError):
        HomeSession(token=TOKEN, tiles=(), factories={"home": FakePage})


# -- über HTTP --------------------------------------------------------------------------------------


def test_home_over_http_with_browser_like_headers():
    home = _home()

    def browser(url):
        parts = urllib.parse.urlsplit(url)
        response, page = request(parts.port, "GET", f"/?{parts.query}")
        assert response.status == 200 and "A öffnen" in page
        assert post_form(parts.port, "/start/a", _form())[0].status == 303
        assert "<h1>Seite A</h1>" in request(parts.port, "GET", f"/?{parts.query}")[1]
        assert post_form(parts.port, "/start/home", _form(), origin="http://boese.example")[0].status == 403
        assert post_form(parts.port, "/start/quit", _form())[0].status == 303
        request(parts.port, "GET", f"/?{parts.query}")

    serve(home, browser, timeout=10, grace=5)
    assert home.finished


def test_referrer_policy_keeps_origin_header():
    """Bei `no-referrer` senden Browser `Origin: null`, und die Origin-Prüfung lehnt jedes Formular ab."""
    assert SECURITY_HEADERS["Referrer-Policy"] == "same-origin"


# -- Verdrahtung in der CLI -------------------------------------------------------------------------


def test_cli_start_wires_demo_setup_and_run(monkeypatch, capsys):
    seen = []

    def serve_page(page):
        assert isinstance(page, HomeSession)
        page.submit("start/demo", {"token": page.token})
        seen.append(type(page.current).__name__)
        page.submit("start/setup", {"token": page.token})
        seen.append(type(page.current).__name__)
        page.submit("start/quit", {"token": page.token})

    monkeypatch.setattr(cli, "_serve_page", serve_page)
    monkeypatch.setattr(cli, "default_credential_store", lambda: EnvCredentialStore({}))
    assert cli.main(["start"]) == 0
    assert seen == ["ReviewSession", "SetupSession"]
    assert "PaperPilot beendet" in capsys.readouterr().out


def test_demo_page_writes_only_after_approval():
    page = cli._demo_page(None, TOKEN)
    assert isinstance(page, ReviewSession) and page.plan.plans
    folder = page.store.location
    assert "paperpilot-demo-" in folder
    labels = {f"label-{n}": p.classification.label for n, p in enumerate(page.plan.plans)}
    result = page.approve({"token": TOKEN, **labels})
    assert result.applied and folder in page.page()


def test_start_status_without_and_with_credentials(monkeypatch):
    monkeypatch.setattr(cli, "default_credential_store", lambda: EnvCredentialStore({}))
    assert cli._start_status() == [("Postfach fehlt", False), ("KI-Schlüssel (Groq) fehlt", False)]
    env = {"PAPERPILOT_IMAP_USER": "u@x.example", "PAPERPILOT_IMAP_PASSWORD": "p", "PAPERPILOT_GROQ_API_KEY": "k"}
    monkeypatch.setattr(cli, "default_credential_store", lambda: EnvCredentialStore(env))
    assert all(ok for _, ok in cli._start_status())


def _creds(monkeypatch, **values):
    env = {"PAPERPILOT_GROQ_API_KEY": "gsk-test", **values}
    monkeypatch.setattr(cli, "default_credential_store", lambda: EnvCredentialStore(env))


def test_run_page_explains_missing_setup(monkeypatch):
    monkeypatch.setattr(cli, "default_credential_store", lambda: EnvCredentialStore({}))
    with pytest.raises(StartError, match="KI-Schlüssel"):
        cli._run_page(None, TOKEN)
    _creds(monkeypatch)
    with pytest.raises(StartError, match="Postfach noch nicht eingerichtet"):
        cli._run_page(None, TOKEN)


class FakeImap:
    mails = []
    error = None

    def __init__(self, host, user, password):
        self.args = (host, user, password)

    def fetch(self, since=None):
        if FakeImap.error:
            raise FakeImap.error
        return iter(FakeImap.mails)


def test_run_page_hides_server_errors_and_reports_empty_inbox(monkeypatch):
    _creds(monkeypatch, PAPERPILOT_IMAP_USER="u@x.example", PAPERPILOT_IMAP_PASSWORD="geheim")
    monkeypatch.setattr(cli, "ImapSource", FakeImap)
    FakeImap.error = imaplib.IMAP4.error("LOGIN failed for u@x.example")
    with pytest.raises(StartError) as exc:
        cli._run_page(None, TOKEN)
    assert "u@x.example" not in str(exc.value) and "nicht erreichbar" in str(exc.value)
    FakeImap.error = None
    FakeImap.mails = []
    with pytest.raises(StartError, match="Keine neuen Mails"):
        cli._run_page(None, TOKEN)


def test_run_page_plans_without_writing(monkeypatch, make_mail, tmp_path):
    _creds(monkeypatch, PAPERPILOT_IMAP_USER="u@x.example", PAPERPILOT_IMAP_PASSWORD="geheim")
    monkeypatch.setattr(cli, "ImapSource", FakeImap)
    monkeypatch.setattr(cli, "make_classifier", lambda name, rules, creds: RuleClassifier(rules))
    monkeypatch.setattr(cli, "make_store", lambda rules, creds: cli.LocalStore(tmp_path / "ablage"))
    FakeImap.error = None
    FakeImap.mails = [make_mail("Ihre Rechnung", "Zahlbar bis 15.12.2026.")]
    page = cli._run_page(None, TOKEN)
    assert isinstance(page, ReviewSession) and len(page.plan.plans) == 1
    assert not (tmp_path / "ablage").exists() or not any((tmp_path / "ablage").rglob("*.md"))


def test_after_setup_opens_run_only_when_requested():
    class Setup(SetupSession):
        def __init__(self, review):
            self.review_requested = review

    assert cli._after_setup(Setup(True)) == "run"
    assert cli._after_setup(Setup(False)) is None
    assert cli._after_setup(FakePage(TOKEN)) is None
