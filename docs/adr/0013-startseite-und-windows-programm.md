# 0013: Startseite im Browser und Windows-Programm mit PyInstaller

- Status: Akzeptiert
- Datum: 2026-12-09
- Erster Teil von Roadmap 9 (Programm zum Doppelklicken)

## Kontext

Bericht mit Freigabe ([ADR 0009](0009-bericht-mit-freigabe-im-browser.md)) und Einrichtungsassistent ([ADR 0010](0010-persoenliche-einstellungen.md)) laufen als lokale Seiten, werden aber einzeln aus dem Terminal gestartet (`paperpilot run --browser`, `paperpilot setup`). Wer kein Python installiert hat und kein Terminal öffnen will, kommt nicht an sie heran. Gebraucht werden ein gemeinsamer Einstieg und ein Programm, das sich per Doppelklick starten lässt, zunächst für Windows.

Langfristig soll PaperPilot ein eigenes Fenster bekommen. Der Einstieg muss deshalb so gebaut sein, dass später ein Fenster um dieselben Seiten gelegt werden kann, ohne sie neu zu schreiben.

## Optionen

Einstieg:
1. Je Unterbefehl ein eigener Server, das Programm startet nacheinander Assistent und Lauf.
2. Eine Startseite als weitere `LocalPage`, die Demo, Assistent und Lauf als Unterseiten unter demselben Server und Token öffnet.

Programm:
1. PyInstaller, eine Datei (`--onefile`), gebaut in GitHub Actions auf `windows-latest`.
2. Briefcase oder Nuitka (Installer bzw. Kompilierung, mehr Aufwand, langsamere Builds).
3. Nur `pip install` und eine Verknüpfung (braucht Python auf dem Rechner).

## Entscheidung

**Startseite als `LocalPage` (Option 2) und PyInstaller in GitHub Actions (Option 1).**

- **`HomeSession` hält höchstens eine Unterseite.** Formulare `start/<kachel>`, `start/home` und `start/quit` gehören der Startseite, alle anderen gehen unverändert an die Unterseite. Über der Unterseite steht „Zur Startseite“. `ReviewSession` und `SetupSession` bleiben unverändert; ihre Schutzmaßnahmen (Token, Origin-Prüfung, CSP, nur 127.0.0.1) gelten weiter, weil es derselbe Server ist.
- **Fabriken statt Abhängigkeiten.** Die Startseite kennt weder Netz, Schlüsselbund noch Dateien. `cli.home_session()` übergibt je Kachel eine Fabrik (`PageFactory`), die die Unterseite baut oder mit `StartError` und einem Text für Menschen ablehnt (z. B. „Postfach noch nicht eingerichtet“). So bleibt `cli.py` die Kompositionswurzel und die Startseite ohne HTTP testbar.
- **Demo ohne Zugangsdaten.** Die Demo-Kachel plant die Beispielmails mit den Stichwort-Regeln und zeigt sie als Freigabeseite; abgelegt wird erst nach „Freigeben“, jedes Mal in einen neuen Ordner im Temp-Verzeichnis. Nichts wird gelöscht oder überschrieben (Regel 3).
- **Echter Lauf fragt nie im Terminal.** Fehlen Schlüssel oder Postfach, erscheint ein Hinweis auf der Startseite. Serverantworten des Postfachs werden nicht angezeigt (Regel 6).
- **Programm:** `packaging/launcher.py` ruft ohne Argumente `paperpilot start` auf, mit Argumenten verhält es sich wie `paperpilot`. Die Exe enthält die Extras `keyring` (Windows-Anmeldeinformationsverwaltung) und `pdf`. Die Konsole bleibt sichtbar: Sie zeigt, dass PaperPilot läuft, und Schließen beendet es. Die CI baut die Exe, startet sie mit `--version`, `demo` und `login --status` und lädt sie als Artefakt hoch.

## Folgen

- Ein Doppelklick reicht für Demo, Einrichtung und Lauf; Python muss nicht installiert sein.
- **Später ein eigenes Fenster:** `server.serve()` bekommt den Browser als Funktion (`open_browser`). Ein Fenster (z. B. ein eingebettetes WebView) kann diese Funktion ersetzen und dieselbe Adresse anzeigen; Seiten und Server bleiben gleich.
- Die Exe ist nicht signiert. Windows SmartScreen warnt beim ersten Start („Weitere Informationen“ > „Trotzdem ausführen“). Eine Signatur braucht ein Zertifikat und ist ein eigener Schritt von Roadmap 9, ebenso macOS und die Veröffentlichung als Release.
- `--onefile` entpackt sich bei jedem Start in einen Temp-Ordner; der Start dauert dadurch einige Sekunden.
- Beim Bau fiel auf, dass `Referrer-Policy: no-referrer` Browser dazu bringt, bei Formularen `Origin: null` zu senden, sodass die Origin-Prüfung jedes Formular ablehnte. Die Seiten senden jetzt `same-origin`; die Adresse mit Token geht weiterhin an keine fremde Seite.
