# D3 – Meetings und Arbeitsprozesse

> Issue [#7](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/issues/7) · Fassung 1 vom 30.11.2026 · wird nach jeder Retro angepasst.

## Grundidee: niemand wartet auf jemanden

Jede Aufgabe kann von **einer Person allein** von der Karte bis zum Merge erledigt werden. Abstimmung passiert im Kanban, in PRs und im Meeting am Modultag, aber kein Schritt hängt davon ab, dass eine bestimmte Person erreichbar ist. Hintergrund: In unserer Gruppe ist die Verfügbarkeit unterschiedlich. Ein Pflicht-Review hätte bei P2 die Arbeit blockiert.

```mermaid
flowchart LR
    K[Karte im Kanban<br/>Todo] --> IP[In Progress<br/>sich zuweisen]
    IP --> BR[Branch nach D2]
    BR --> PR[Pull Request<br/>Checkliste]
    PR --> M[Merge]
    M --> D[Done<br/>Issue geschlossen]
    D --> Z[Zeitlog-Zeile]
```

---

## 1. Meetings

| Meeting | Wann | Dauer | Inhalt | Ergebnis |
|---|---|---|---|---|
| **Taskplanung** | Beginn jedes Modultags | 10 min | Kanban durchgehen: Was ist Done, was blockiert, wer nimmt welche Karte? Neue Aufträge als Karten erfassen. | Jede anwesende Person hat eine Karte in In Progress |
| **Abschluss / Retro** | Ende jedes Modultags | 5 min | Was lief gut? Was verbessern wir nächste Woche? | 1 Verbesserung als Notiz unten im Retro-Log |
| **Team-Fachgespräch / Lerncheck** | Woche 2, 3, 5, 6, 7, 9 (Vorgabe TBZ) | 30 min | Fachliches Review mit der Lehrperson | Feedback wird als Karte im Kanban erfasst |
| **Ad hoc** | bei Bedarf | kurz | Frage zu einem PR oder Blocker, im PR-Kommentar oder Issue | Entscheid steht im Issue/PR |

**Agenda Taskplanung (fix, damit es schnell geht):**
1. Done-Spalte: was wurde seit letzter Woche erledigt? (2 min)
2. In Progress / Review: hängt etwas? (3 min)
3. Nächste Aufträge laut Modulplan verteilen (4 min)
4. Termine: nächstes Fachgespräch, Abgaben (1 min)

Wer nicht dabei ist, sieht den Stand im Kanban und nimmt sich selbst eine freie Karte aus Todo.

## 2. Rollen

| Rolle | Aufgabe | Aktuell |
|---|---|---|
| Product Owner | Reihenfolge im Backlog, Abnahmekriterien der Stories | Silvan |
| Moderator / Timekeeper | Führt durch Taskplanung und Retro, achtet auf die Zeit | Silvan |
| Entwickler | Setzt Karten um (Code, Doku, Theorie) | alle |
| Board-Pflege | Hält Karten in der richtigen Spalte, schliesst Issues | wer die Karte bearbeitet |

Rollen können an jedem Modultag in der Taskplanung neu verteilt werden. Ziel: Jede Person macht im Lauf des Moduls Theorie **und** Praxis (Code, CI/CD).

## 3. Kanban

Board: [GitHub Projects](https://github.com/users/SilvanHahnTBZ/projects/1)

| Spalte | Bedeutung | Regel |
|---|---|---|
| Backlog | später, noch nicht geplant | – |
| Todo | für die nächsten Modultage geplant | immer mindestens 2 freie Karten, damit niemand Leerlauf hat |
| In Progress | jemand arbeitet daran | Karte ist zugewiesen, max. 2 Karten pro Person |
| Review | PR ist offen | wird beim Merge auf Done gesetzt |
| Done | gemergt, Issue geschlossen | – |

Jeder Auftrag (T, P, D, US, Z) ist ein Issue. Karten, die länger als eine Woche in In Progress liegen, werden in der Taskplanung angesprochen.

## 4. Pull Request und Review

**Bedingungen für jeden Merge in `main`:**

- [ ] Abnahmekriterien der Story bzw. Anforderungen des Auftrags erfüllt
- [ ] Tests lokal grün (`pytest -v`) und Linter sauber (`ruff check .`), ab P3 zusätzlich **CI grün**
- [ ] Pro Endpoint Happy und Sad Paths, Tests mit JavaDoc-Kommentaren
- [ ] Keine Secrets im Code, kein Zugriff auf die Datenbank des anderen Dienstes
- [ ] Neue Dokumente in der README verlinkt
- [ ] Ich kann jede geänderte Zeile im Fachgespräch erklären

**Wer reviewt?** Die Person, die den PR öffnet, prüft ihn selbst anhand der Checkliste (Selbstreview) und darf danach mergen. Ist ein anderes Teammitglied verfügbar, ist ein Review mit Kommentar im PR **erwünscht, aber keine Bedingung**.

Warum so:
- Ein Pflicht-Review durch eine zweite Person blockiert die Arbeit, wenn diese nicht verfügbar ist. Das widerspricht dem Ziel von CI (T3), kleine Änderungen schnell nach `main` zu bringen.
- Die objektive Prüfung übernehmen die automatischen Tests und ab P3 die Pipeline. Ein roter Test verhindert den Merge, egal wer den PR geöffnet hat.
- Die Checkliste steht in jedem PR und ist damit für die Lehrperson sichtbar.
- Nachteil, den wir bewusst akzeptieren: Das Vier-Augen-Prinzip fehlt, und Wissen verteilt sich weniger. Ausgleich: Jede Person erklärt ihre Änderungen im Fachgespräch, und die Doku pro Auftrag ist so geschrieben, dass andere sie nachvollziehen können.

## 5. Zeitlog

[Google Sheet](https://docs.google.com/spreadsheets/d/12KcGT1z2t_Fag7OSbxu6rCZNN7VGnC3hw1QQB_7yJAM/edit): pro Aufgabe eine Zeile mit Datum, Person, `#Issue · Auftrag`, Beschreibung und Minuten. Eintrag direkt nach dem Merge (D4).

## 6. KI-Nutzung

Pro zentraler Abgabe ein KI-Nachweis am Ende des Dokuments (Vorlage TBZ): Prompt, geprüfte Aussage, Validierung, Anpassung, eigener Entscheid. Übernommener Code wird lokal ausgeführt und muss erklärt werden können.

---

## Retro-Log

| Datum | Gut | Verbessern |
|---|---|---|
| 2026-11-16 | Theorie T1–T4 mit Quellen und Transfer aufs Projekt abgeschlossen | Verständnisfragen gesammelt stellen statt einzeln (spart Zeit) |
| 2026-11-23 | P2: alle drei Stories mit Tests in einem Tag umgesetzt | Prozesse (D2/D3) vor dem Programmieren festhalten, nicht nachher |
| 2026-11-30 | D2/D3 dokumentiert, Docker Compose erstmals getestet | Review-Pflicht entfernt, damit Arbeit nicht blockiert |
