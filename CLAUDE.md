# CLAUDE.md – Übergabe und Arbeitsregeln

Diese Datei ist der Einstieg für jede Weiterentwicklung (Mensch oder KI-Agent). Sie beschreibt den Stand, die Regeln und die nächsten Schritte. Sprache im Projekt: Deutsch (Code-Bezeichner Englisch).

## Was PaperPilot ist

Eine Python-CLI, die Mails klassifiziert, Mails und Anhänge nach Namenskonvention ablegt, Fristen als `.ics` exportiert, einen Bewerbungs-Tracker pflegt und die Trefferquote auf einem Testset misst. Schwerpunkte: nachvollziehbare Architektur (Ports und Adapter, ADRs), Human-in-the-loop und Messbarkeit. Überblick: [README.md](README.md), Details: [docs/](docs/), Entscheidungen: [docs/adr/](docs/adr/README.md).

Ziel (siehe [docs/roadmap.md](docs/roadmap.md)): Eine fest eingebaute KI erkennt Kategorie und Angaben jeder Mail, abgelegt wird in einer Ordnerstruktur aus wählbaren Kategorien, lokal oder in Google Drive, bedienbar ohne Terminal über eine lokale Seite im Browser.

## Stand (v0.1.0 + Roadmap 0–8, 27.11.2026)

- Kern fertig und getestet: Quellen (JSON, IMAP lesend), Regel-Klassifizierer, Namenskonvention, Fristen + iCalendar, Ablage mit Duplikat-Index und Lauf-Stand, Tracker, Bericht, Evaluation, CLI (`demo`, `run`, `eval`, `init`).
- Phase 0 (Architektur-Grundlage) erledigt: Ports in `ports.py` (`MailSource`, `Classifier`, `StorageTarget`, `CredentialStore`), `MemoryStore`, `EnvCredentialStore`, Vertragstest für Ablageziele, ADR 0001 bis 0006.
- Roadmap 1 erledigt: Zugangsdaten im Schlüsselbund (`paperpilot login`/`logout`, `KeyringCredentialStore`), Sicherheitskonzept in [docs/security.md](docs/security.md).
- 282 Tests grün, Abdeckung 97 %, `ruff` und `mypy --strict` sauber. CI auf Python 3.11 bis 3.13 prüft zusätzlich Format, Abdeckung ≥ 85 %, Demo-Lauf und `eval --min-accuracy 0.85`.
- Evaluation Regeln: 90,4 % Label, 94,2 % Gruppe, 11,5 % `unklar` auf 52 Mails. Siehe [docs/evaluation.md](docs/evaluation.md).
- Roadmap 2 erledigt: KI-Schicht in `ai/` (Port `LanguageModel`, Groq voreingestellt und einziger Gratis-Anbieter, mit `openai/gpt-oss-120b` als Reserve-Modell bei erschöpftem Kontingent ([ADR 0012](docs/adr/0012-zweites-groq-modell-als-reserve.md)), Claude optional mit eigenem Schlüssel und überall als kostenpflichtig gekennzeichnet, `PAID_PROVIDERS` in `ai/providers.py`), Vorfilter, strenge Antwortprüfung, `paperpilot login --ai`. Standard Groq von Kai bestätigt ([ADR 0007](docs/adr/0007-ki-schicht-mit-austauschbaren-modellen.md)).
- Roadmap 3 erledigt: `enabled` an Kategorien/Gruppen (Aktion `skip`), Übersichtstabelle pro Zielordner über `StorageTarget.append_rows`.
- Roadmap 7 erledigt: Google Drive als Ablageziel (`drive/`, `DriveStore`, `paperpilot login --google`, `[storage]`), [ADR 0008](docs/adr/0008-google-drive-adapter.md). Nicht gegen echtes Drive getestet; braucht einen OAuth-Client (Desktop-App), siehe `docs/google-drive.md`.
- Roadmap 6 erledigt (Kategorien): `paperpilot run --browser` zeigt den Plan als lokale Seite (`web/`), Korrektur pro Mail, „Freigeben“ führt mit `FixedClassifier` genau das Gezeigte aus, [ADR 0009](docs/adr/0009-bericht-mit-freigabe-im-browser.md).
- Roadmap 4 erledigt: KI liest Betrag, Belegdatum, Nummer, Frist aus Mail und PDF (`fields.py`, `pdftext.py`, Extra `[pdf]`), Scans gehen in den Eingang, Angaben in Übersicht, Bericht und Browser-Korrektur, [ADR 0011](docs/adr/0011-angaben-aus-mail-und-pdf.md). Angaben nie in die abgelegte Datei schreiben (Hash, Duplikat-Schutz).
- Roadmap 5 erledigt: `data/testset.jsonl` (208 Mails, `tools/make_testset.py`, nie von Hand ändern), `eval --testset angaben --split --json --provider`. Regeln: 76,4 % dev, 39,1 % holdout; Groq: 99,3 % dev, 98,4 % holdout. Optimieren nur auf `dev`.
- Roadmap 8 erledigt (ohne Doppelklick-Start, der kommt mit 9): `paperpilot setup` (`web/setup.py`), Wahlen in `settings.toml` über `settings.py`, [ADR 0010](docs/adr/0010-persoenliche-einstellungen.md).
- Roadmap 9 begonnen (09.12.2026): `paperpilot start` (Startseite, `web/home.py`) und `PaperPilot.exe` aus `.github/workflows/windows-app.yml` (PyInstaller, `packaging/launcher.py`, unsigniert), [ADR 0013](docs/adr/0013-startseite-und-windows-programm.md). Die Exe ist nur in der CI auf Windows gebaut; Doppelklick auf einem echten Windows-Rechner beim ersten Test prüfen. Ziel später: eigenes Fenster um dieselben Seiten (statt Browser über `open_browser` in `serve()`).
- Groq gegen die echte Schnittstelle geprüft (09.12.2026): 99,3 % Label auf dev, 98,4 % auf holdout, siehe [docs/evaluation.md](docs/evaluation.md#ergebnisse). Groq lehnt den Standard-User-Agent von Python mit 403 ab; `ai/http.py` sendet deshalb `paperpilot/<version>`.
- **Nicht verifiziert:** Claude gegen die echte Schnittstelle (nur Attrappen in `tests/test_ai_models.py`). Beim ersten echten Lauf prüfen: Claude mit `client.beta.messages.create`, `betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`. Notfalls `fallbacks`/`betas` in `ai/anthropic.py` entfernen. Nur Anbieter ohne Kreditkarte/Abrechnung werden voreingestellt (Kai, 27.11.2026); geprüfte Kandidaten in `docs/ai-providers.md`.
- Paketname `paperpilot-ops` (PyPI-Name `paperpilot` ist vergeben), Importpaket `paperpilot_ops`, Befehl `paperpilot`. Repo: `trais92/paperpilot`.

## Nicht verhandelbare Regeln

1. **Keine echten Daten im Repo.** Beispiel- und Testdaten sind erfunden und nutzen `.example`-Domains. Keine realen Namen, Firmen, Adressen, Beträge.
2. **Least Privilege.** Postfach nur lesen (`readonly`, `BODY.PEEK`). Nie Mails senden, verschieben, löschen oder als gelesen markieren. Externe Dienste bekommen das engste mögliche Recht (z. B. Google Drive nur `drive.file`).
3. **Nie überschreiben, nie löschen** in der Ablage. Kollisionen bekommen `-2`, `-3`.
4. **Trockenlauf ist Standard.** Alles mit Seiteneffekt nur bei `--apply`. Neue Seiteneffekte gehören in die Ausführungsphase von `pipeline.run()`, nie in `plan_mail()`.
5. **Unsicher heißt `unklar`.** Jeder Klassifizierer fällt bei Fehlern auf `unklar` zurück, nie auf eine geratene Kategorie. Auch kein stiller Rückfall von der KI auf die Regeln.
6. **Zugangsdaten nur über `CredentialStore`.** Dauerhaft gespeichert werden sie ausschließlich im Schlüsselbund des Betriebssystems ([ADR 0004](docs/adr/0004-zugangsdaten-im-schluesselbund.md)). Nie in Dateien, im Lauf-Stand, in Logs, im Bericht oder in Fehlermeldungen.
7. **Kern bleibt ohne Abhängigkeiten.** Zusätzliche Pakete nur als optionales Extra in `pyproject.toml` (`[project.optional-dependencies]`), mit Import erst in der Funktion.
8. **Kern nur über Ports.** `pipeline.py`, `evaluate.py` und der Bericht hängen nur von `ports.py` ab, nie von einem konkreten Adapter. Ein neuer Adapter besteht den Vertragstest seines Ports (z. B. `tests/test_storage_contract.py`).
9. **Testset nicht auswendig lernen.** Regeln nicht gezielt auf Fehlfälle aus `eval_set.jsonl` anpassen. Für Optimierung zuerst ein separates Dev-/Holdout-Set anlegen.

## Entwickeln und testen

```bash
pip install -e ".[dev]"
pytest -q                               # alle Tests
pytest tests/test_pipeline.py -q        # nur Pipeline
ruff check . && ruff format --check .
mypy                                    # strenge Typprüfung (src/)
pytest --cov=paperpilot_ops             # Abdeckung, CI verlangt ≥ 85 %
paperpilot demo --reset                 # Ende-zu-Ende auf Beispieldaten
paperpilot eval --min-accuracy 0.85     # Qualitätsschwelle wie in der CI
```

Bei Regeländerungen (`default_rules.toml`) immer `paperpilot eval` vorher und nachher vergleichen und die Zahlen in `README.md` und `docs/evaluation.md` aktualisieren, falls sie sich ändern.

## Code-Landkarte

| Datei | Inhalt | Achtung |
|---|---|---|
| `src/paperpilot_ops/ports.py` | Protokolle `MailSource`, `Classifier`, `LanguageModel`, `StorageTarget`, `CredentialStore`, `MutableCredentialStore` | Verträge stehen in den Docstrings, Änderungen brauchen ein ADR |
| `src/paperpilot_ops/credentials.py` | `EnvCredentialStore`, `KeyringCredentialStore`, `ChainedCredentialStore`, fest vereinbarte Schlüssel `KEYS` | Neue Zugangsdaten zuerst in `KEYS` eintragen; Fehlermeldungen nie mit Wert |
| `src/paperpilot_ops/cli.py` | Argumente, Unterbefehle, Verdrahtung der Adapter | Demo-/Testdaten über `importlib.resources` |
| `src/paperpilot_ops/pipeline.py` | `plan_mail()` (rein), `run()` (führt aus), `render_report()` | Planen ohne Seiteneffekte halten |
| `src/paperpilot_ops/classify.py` | `RuleClassifier` (Vorfilter, Vergleichswert, Demo), `FixedClassifier` (freigegebener Plan) | |
| `src/paperpilot_ops/ai/` | `AIClassifier`, `PrefilteredClassifier`, Adapter `OpenAICompatibleModel`/`AnthropicModel`/`FallbackModel`, `providers.py` | Antworten nie ungeprüft übernehmen; neuer Anbieter: Eintrag in `providers.py`, `AI_PROVIDERS` in `config.py`, Schlüssel in `KEYS` |
| `src/paperpilot_ops/fields.py`, `pdftext.py` | Prüfung der Angaben (`Fields`), PDF-Text über optionales `pypdf` | Ungültiges bleibt leer, Meldungen ohne Wert; `None` (unbekannt) ≠ `""` (Scan) |
| `src/paperpilot_ops/settings.py` | `settings.toml` laden/speichern, `apply_settings()` | Nie Zugangsdaten hier; Tests setzen `PAPERPILOT_CONFIG_DIR` (conftest) |
| `src/paperpilot_ops/web/` | `page.py` (Vertrag `LocalPage`), `home.py` (`HomeSession`, Startseite mit Unterseiten), `review.py` (`ReviewSession`), `setup.py` (`SetupSession`), `server.py` (`serve()`, 127.0.0.1, Token, CSP) | Kein JavaScript; jeder Mailwert durch `html.escape`; Ausführen nur in `approve()` |
| `src/paperpilot_ops/composition.py` | `make_classifier()`, einziger Ort, der Ports mit Adaptern verbindet | Neue Klassifizierer hier und in `CLASSIFIERS` eintragen |
| `src/paperpilot_ops/config.py` | TOML laden, `Rules.folder_for()` | Unbekannte Gruppe ist ein Fehler beim Laden |
| `src/paperpilot_ops/default_rules.toml` | Standardregeln | Paketdaten, in `pyproject.toml` gelistet |
| `src/paperpilot_ops/deadlines.py` | Fristen, `.ics` | Satz-Split darf Datumspunkte nicht trennen |
| `src/paperpilot_ops/store.py` | `LocalStore`, `MemoryStore`, Übersichtstabellen, Tracker, Fristen | Tabellen nur über `append_rows`, Tracker/Fristen über `read_text`/`write_text`, nie über Pfade; Metadaten in `.paperpilot/` |
| `src/paperpilot_ops/drive/` | `oauth.py` (PKCE, Rückruf 127.0.0.1), `api.py` (`DriveApi`), `store.py` (`DriveStore`) | Nur Scope `drive.file`; nie eine Lösch-Methode einbauen; Tests gegen `tests/fake_drive.py` |
| `src/paperpilot_ops/naming.py` | Dateinamen, Firmenname | Ändert sich die Konvention, ändern sich Hashes nicht (Hash über Inhalt) |
| `src/paperpilot_ops/evaluate.py` | Metriken (Labels, Angaben, Verwechslungen), Splits, JSON | |
| `packaging/launcher.py`, `.github/workflows/windows-app.yml` | Einstieg und Bau der Windows-Exe | Ohne Argumente `start`; Paketdaten über `--collect-data` |
| `tools/make_testset.py` | Erzeugt `data/testset.jsonl` deterministisch | Nach Änderung neu erzeugen; Test prüft Übereinstimmung |
| `src/paperpilot_ops/data/` | `demo_inbox.json`, `eval_set.jsonl` | Nur erfundene Daten |

## Nächste Schritte (priorisiert)

Vollständig mit Fertig-Kriterien in [docs/roadmap.md](docs/roadmap.md). Als Nächstes:

1. **Angaben schärfen:** Die KI meldet zu oft eine Nummer (Holdout-Precision 0,57). Prompt bzw. Definition von „Nummer“ nur auf `dev` verbessern, holdout danach einmal messen.
2. **Programm fertigstellen** (Roadmap 9): Exe auf echtem Windows testen, Signatur, Release per Tag, macOS, später eigenes Fenster.

## Bekannte Schwächen

- Teilstring-Suche ohne Wortgrenzen und ohne Stemming (siehe Fehleranalyse).
- `confidence` ist ein Abstandsmaß, keine kalibrierte Wahrscheinlichkeit.
- IMAP-`SINCE` arbeitet tagesgenau. Der genaue Vergleich passiert danach in Python. Bei sehr großen Postfächern ist der erste Lauf langsam.
- Mails werden als Markdown abgelegt (kein PDF), HTML-only-Mails liefern leeren oder rohen HTML-Text.
- `.ics`-Zeiten sind „floating“ (ohne Zeitzone).

## Arbeitsweise

- Kleine Commits mit deutscher Beschreibung. Jede Funktionsänderung bekommt einen Test.
- Architekturentscheidungen bekommen ein ADR in `docs/adr/` (Vorlage dort). Akzeptierte ADRs werden nicht umgeschrieben, sondern ersetzt.
- Neue Abhängigkeiten nur als optionales Extra, mit Import in der Funktion (Regel 7). Für den Typcheck in `pyproject.toml` unter `[[tool.mypy.overrides]]` eintragen.
- `main` muss immer grün sein. Größere Änderungen über einen Branch und Pull Request.
- README-Beispielausgaben nach Änderungen am Bericht neu erzeugen (`paperpilot demo --reset`).
