"""Startseite: ein Einstieg für alle lokalen Seiten (Demo, Einrichtung, Sortieren mit Freigabe), ADR 0013.

Die Startseite ist selbst eine `LocalPage` und hält höchstens eine Unterseite (`ReviewSession`,
`SetupSession`). Solange eine Unterseite offen ist, leitet sie Anzeige und Formulare an diese weiter
und blendet oben „Zur Startseite“ ein. So bleibt ein einziger Server mit einem Token, und die
Unterseiten bleiben unverändert und für sich testbar.

Was eine Unterseite braucht (Schlüsselbund, KI, Postfach), baut die Kommandozeile als
Kompositionswurzel und übergibt es als Fabrik (`PageFactory`). Die Startseite selbst kennt weder
Netz noch Dateien und ist ohne HTTP testbar.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

from .page import FormError, LocalPage, UnknownAction, escape, layout

__all__ = ["HOME_ACTIONS", "HomeSession", "PageFactory", "StartError", "Tile"]

PageFactory = Callable[[str], LocalPage]
"""Baut eine Unterseite mit dem Token der Startseite. Wirft `StartError`, wenn es noch nicht geht."""

HOME_PREFIX = "start/"
HOME_ACTIONS = ("home", "quit")


class StartError(RuntimeError):
    """Eine Unterseite kann noch nicht starten (z. B. Postfach nicht eingerichtet). Text für Menschen."""


@dataclass(frozen=True)
class Tile:
    """Eine Kachel der Startseite. `name` ist zugleich die Aktion `start/<name>`."""

    name: str
    title: str
    text: str
    button: str
    primary: bool = False


@dataclass
class HomeSession:
    """Zustand der Startseite. Endet erst mit „Beenden“, nicht mit dem Ende einer Unterseite."""

    token: str
    tiles: Sequence[Tile]
    factories: Mapping[str, PageFactory]
    status: Callable[[], Sequence[tuple[str, bool]]] = lambda: ()
    follow_up: Callable[[LocalPage], str | None] = lambda page: None
    version: str = ""
    current: LocalPage | None = None
    quit: bool = False
    notice: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        missing = {t.name for t in self.tiles} - set(self.factories)
        if missing or HOME_ACTIONS[0] in self.factories or HOME_ACTIONS[1] in self.factories:
            raise ValueError(f"Kacheln und Fabriken passen nicht zusammen: {sorted(missing)}")

    @property
    def finished(self) -> bool:
        return self.quit

    # -- Aktionen ------------------------------------------------------------------------------
    def submit(self, action: str, form: Mapping[str, str]) -> None:
        """`start/<kachel>`, `start/home` und `start/quit` gehören der Startseite, alles andere der Unterseite."""
        if action.startswith(HOME_PREFIX):
            self._home_action(action.removeprefix(HOME_PREFIX), form)
            return
        if self.current is None:
            raise UnknownAction(action)
        self.current.submit(action, form)
        if self.current.finished:
            nxt = self.follow_up(self.current)
            if nxt is not None:
                self._open(nxt)

    def _home_action(self, name: str, form: Mapping[str, str]) -> None:
        if name not in (*HOME_ACTIONS, *self.factories):
            raise UnknownAction(HOME_PREFIX + name)
        if self.quit:
            raise FormError("PaperPilot ist schon beendet.")
        if form.get("token") != self.token:
            raise FormError("Ungültiges Formular.")
        self.notice = ""
        if name == "home":
            self.current = None  # eine offene Freigabe verfällt dabei, geschrieben wurde noch nichts
        elif name == "quit":
            self.current = None
            self.quit = True
        else:
            self._open(name)

    def _open(self, name: str) -> None:
        try:
            self.current = self.factories[name](self.token)
        except StartError as exc:
            self.current = None
            self.notice = str(exc)

    # -- Seiten --------------------------------------------------------------------------------
    def page(self) -> str:
        if self.quit:
            return layout("PaperPilot beendet", "<p>Das Browserfenster und das Programmfenster können zu.</p>")
        if self.current is not None:
            return self._with_nav(self.current.page())
        return self._home_page()

    def _form(self, name: str, label: str, primary: bool = False) -> str:
        css = ' class="primary"' if primary else ""
        return (
            f'<form method="post" action="/{HOME_PREFIX}{escape(name)}">'
            f'<input type="hidden" name="token" value="{escape(self.token)}">'
            f'<button type="submit"{css}>{escape(label)}</button></form>'
        )

    def _with_nav(self, html_page: str) -> str:
        """Setzt „Zur Startseite“ über den Inhalt der Unterseite, ohne diese zu ändern."""
        nav = f'<nav class="actions">{self._form("home", "← Zur Startseite")}</nav>'
        return html_page.replace("<main>", f"<main>{nav}", 1)

    def _home_page(self) -> str:
        notice = f'<p class="notice bad" role="status">{escape(self.notice)}</p>' if self.notice else ""
        status = "".join(
            f'<li class="{"ok" if ok else "bad"}">{"✓" if ok else "○"} {escape(text)}</li>'
            for text, ok in self.status()
        )
        status_html = f"<section><h2>Stand</h2><ul>{status}</ul></section>" if status else ""
        tiles = "".join(
            f"<section><h2>{escape(t.title)}</h2><p>{escape(t.text)}</p>{self._form(t.name, t.button, t.primary)}"
            "</section>"
            for t in self.tiles
        )
        version = f" · Version {escape(self.version)}" if self.version else ""
        body = (
            f"{notice}"
            '<p class="lead">Mails aus dem Postfach mit KI einsortieren: Rechnungen, Verträge, Fristen. '
            "Du siehst vorher, was passiert, und gibst es frei.</p>"
            f"{tiles}{status_html}"
            f'<div class="actions">{self._form("quit", "Beenden")}</div>'
            f"<p><small>Läuft nur auf diesem Rechner (127.0.0.1){version}.</small></p>"
        )
        return layout("PaperPilot", body)
