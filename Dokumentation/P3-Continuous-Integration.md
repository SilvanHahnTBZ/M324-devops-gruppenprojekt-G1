# P3 – Continuous Integration

> Issue [#15](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/issues/15) · Stand 30.11.2026 · Grundlage: [T3](../Theorie/T3_Continuous_Integration.md), [D2](D2-Branching-und-SemVer.md), [P2](P2-Applikation-v1.md)

## In 30 Sekunden

Bei jedem Pull Request auf `main` und nach jedem Merge prüft GitHub Actions automatisch beide Dienste:
**Lint → Unit Tests → Integrationstests mit PostgreSQL → Docker-Image bauen → E2E-Test mit beiden Diensten.**
Ist ein Schritt rot, kann der PR nicht gemergt werden. Wir haben zwei Varianten verglichen und die **aufgeteilte Variante B** gewählt.

| Datei | Variante | Auslöser |
|---|---|---|
| [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) | **B – aufgeteilt (final)** | Pull Request auf `main`, Push auf `main`, manuell |
| [`.github/workflows/ci-combined.yml`](../.github/workflows/ci-combined.yml) | A – zusammengefasst (Vergleich) | nur noch manuell |

Pipeline-Läufe: [Actions](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions). Die Lehrperson kann jeden Workflow über **Run workflow** selbst starten.

---

## 1. Grundwissen GitHub Actions

| Begriff | Bedeutung | Bei uns |
|---|---|---|
| **Workflow** | YAML-Datei in `.github/workflows/`, beschreibt die Pipeline | `ci.yml` |
| **Event / Trigger** (`on:`) | Was die Pipeline startet | `pull_request`, `push` auf `main`, `workflow_dispatch` |
| **Job** | Gruppe von Schritten auf einer eigenen, frischen VM (Runner) | z. B. `integration` |
| **Step** | Ein Befehl (`run:`) oder eine fertige Action (`uses:`) | `pytest -m integration` |
| **`needs:`** | Reihenfolge zwischen Jobs. Ohne `needs` laufen Jobs parallel | `e2e` wartet auf `integration` und `build` |
| **Matrix** | Derselbe Job mehrfach mit anderen Werten | einmal pro Dienst |
| **Service-Container** | Zusätzlicher Container für einen Job, z. B. eine Datenbank | PostgreSQL 17 im Job `integration` |
| **Artefakt** | Datei, die ein Job hochlädt und ein anderer herunterlädt | Testberichte, Docker-Image |
| **Cache** | Wiederverwendung zwischen Läufen | pip-Pakete, Docker-Layer |

Quellen: [GitHub Docs – Understanding GitHub Actions](https://docs.github.com/en/actions/about-github-actions/understanding-github-actions), [Workflow-Syntax](https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions), [Service-Container für PostgreSQL](https://docs.github.com/en/actions/use-cases-and-examples/using-containerized-services/creating-postgresql-service-containers).

---

## 2. Teststufen in der Pipeline

| Stufe | Was wird geprüft | Abhängigkeiten | Anzahl | Wo |
|---|---|---|---|---|
| **Lint** | Codestil, ungenutzte Imports, typische Fehler (ruff) | keine | – | `lint-unit` |
| **Unit** | Endpoints mit Happy/Sad Paths, Validierung, Fehlercodes | Fakes statt DB und anderem Dienst | 21 + 18 | `lint-unit` |
| **Integration** | Repository und API mit **echter PostgreSQL-DB**: UNIQUE-Constraint → 409, Zeitzonen, Speichern/Lesen | PostgreSQL-Service-Container | 4 + 3 | `integration` |
| **Build** | Dockerfile baut, Image mit Version | Docker | 2 Images | `build` |
| **Smoke** | Beide Container starten und `/health` antwortet | gebaute Images, docker compose | 2 | `e2e` |
| **E2E / System** | Flugservice prüft Flughäfen über die **echte** API des Flughafenservice: 201 und 422 | beide Dienste, beide DBs | 1 | `e2e` |

Neu in P3 sind die Integrationstests über alle Schichten (`tests/integration/test_api_with_database.py`). Ein Unit Test kann zum Beispiel nicht zeigen, dass PostgreSQL ein doppeltes Kürzel wirklich ablehnt und die API daraus 409 macht.

Die Integrationstests sind mit `@pytest.mark.integration` markiert. Darum laufen sie getrennt:

```text
pytest -m "not integration"   # Unit, ohne Datenbank (lokal und CI)
pytest -m integration         # mit TEST_DATABASE_URL gegen PostgreSQL (CI), sonst SQLite (lokal)
```

---

## 3. Variante B: aufgeteilte Jobs (final)

```mermaid
flowchart LR
    T([PR / Push main]) --> LU1[Lint + Unit<br/>airport-service]
    T --> LU2[Lint + Unit<br/>flight-service]
    LU1 & LU2 --> I1[Integration<br/>airport + PostgreSQL]
    LU1 & LU2 --> I2[Integration<br/>flight + PostgreSQL]
    LU1 & LU2 --> B1[Build Image<br/>airport-service]
    LU1 & LU2 --> B2[Build Image<br/>flight-service]
    B1 & B2 -->|Image als Artefakt| E[E2E<br/>docker compose --no-build]
    I1 & I2 --> E
```

Wichtige Entscheide:

- **Build once, test the same image:** Der Job `build` baut jedes Image einmal und gibt es als Artefakt weiter. Der E2E-Job startet genau diese Images (`docker compose up --no-build`). Damit ist das getestete Image dasselbe, das in P3b publiziert wird.
- **Build-Ergebnis für P3b:** Jedes Image hat den Tag `m324/<dienst>:<version>-<commit>`, z. B. `m324/airport-service:0.1.0-a1b2c3d`. Dazu kommen OCI-Labels für Version, Commit und Quelle. Die Version kommt aus `app/__init__.py` (D2). In P3b kommt nach `build` nur noch ein Schritt zum Pushen in die Registry dazu.
- **Caching:** pip-Cache über `actions/setup-python`, Docker-Layer-Cache über `type=gha`.
- **Fehlerbehandlung:** `fail-fast: false`, damit ein roter Dienst den anderen nicht abbricht. `timeout-minutes` pro Job. Bei einem E2E-Fehler werden die Container-Logs ausgegeben, und `docker compose down -v` räumt immer auf. Ein neuer Push bricht den alten Lauf ab (`concurrency`).
- **Testberichte:** JUnit-XML pro Dienst und Stufe als Artefakt (14 Tage).
- **Docker Compose:** Beide Dienste haben jetzt einen Healthcheck. So wartet `up --wait`, bis `/health` antwortet, und der Flugservice startet erst, wenn der Flughafenservice bereit ist.

## 4. Variante A: ein Job für alles

```mermaid
flowchart LR
    T([PR]) --> S[ein Job: Lint → Unit+Integration airport → Unit+Integration flight → compose build → E2E]
```

Alle Schritte laufen nacheinander auf einer VM mit einem PostgreSQL-Service-Container. Die Images baut `docker compose up --build` direkt vor dem E2E-Test.

---

## 5. Vergleich mit Pipeline-Läufen

Beide Varianten liefen auf demselben Commit, je 1× über den PR und 2× manuell.

| Lauf | Variante | Ergebnis | Gesamtdauer | Runner-Zeit (Summe aller Jobs) |
|---|---|---|---|---|
| [46375512501](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46375512501) | B | grün | 108 s | 213 s |
| [46375792315](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46375792315) | B | grün | 101 s | 207 s |
| [46376029537](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46376029537) | B | grün | 91 s | 166 s |
| [46375512499](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46375512499) | A | grün | 56 s | 56 s |
| [46375796456](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46375796456) | A | grün | 74 s | 74 s |
| [46376033309](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46376033309) | A | grün | 60 s | 60 s |

**Fehlerfall** (absichtlich falscher Unit Test im Flughafenservice, erwartet 200 statt 201, Demo-PR #34, nicht gemergt):

| | Variante B ([Lauf](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46376364089)) | Variante A ([Lauf](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46376364104)) |
|---|---|---|
| Rot nach | 18 s | 28 s |
| Flugservice | **grün** (eigener Job) | **übersprungen**, Zustand unbekannt |
| Folgejobs/-schritte | Integration, Build und E2E übersprungen | Rest des Jobs übersprungen |
| Wo sieht man den Fehler? | rotes Kreuz direkt bei „Lint + Unit (airport-service)“ | im einzigen Job, Schritt suchen |

Log-Auszug (Variante B):

```text
E       assert 201 == 200
E        +  where 201 = <Response [201 Created]>.status_code
FAILED tests/unit/test_create_airport.py::test_create_airport_returns_201_with_generated_id_and_date - assert 201 == 200
============ 1 failed, 20 passed, 4 deselected, 1 warning in 0.26s =============
##[error]Process completed with exit code 1.
```

So liest man das Log: Der Test erwartet 200, die API liefert aber korrekt 201. Der Fehler liegt also im **Test**, nicht in der API. Kein Image wurde gebaut, nichts kam nach `main`.

### Bewertung nach denselben Kriterien

| Kriterium | A – zusammengefasst | B – aufgeteilt |
|---|---|---|
| **Fachliche Korrektheit** | gleiche Tests, gleiche Stufen ✔ | gleiche Tests, gleiche Stufen ✔. Zusätzlich wird im E2E genau das gebaute Image getestet |
| **Stabilität** | 3/3 grün | 3/3 grün |
| **Nachvollziehbarkeit** | ein Job, ein Status. Bei Fehler bleibt der andere Dienst ungeprüft | ein Status pro Dienst und Stufe, getrennte Testberichte, Build-Ergebnis in der Job-Zusammenfassung |
| **Laufzeit** | **schneller**: Ø 63 s, 63 s Runner-Zeit | Ø 100 s, Ø 195 s Runner-Zeit (jeder Job startet eine eigene VM und installiert neu) |
| **Erweiterbarkeit P3b/P4** | Publish müsste in den einen Job | Publish wird ein eigener Job nach `build` |

### Entscheid: Variante B

A ist bei diesem kleinen Projekt rund 40 s schneller. Die Messung hat damit unsere Annahme widerlegt, dass parallele Jobs automatisch schneller sind: Der Start jeder VM und die erneute Installation kosten mehr, als die Parallelität spart. Trotzdem nehmen wir B:

1. **Fehler sind sofort pro Dienst sichtbar.** Im Fehlerfall zeigt B, dass der Flugservice in Ordnung ist. A sagt dazu nichts. Bei zwei unabhängigen Diensten ist das wichtig (T3: schnelles, klares Feedback).
2. **Getestet wird, was ausgeliefert wird.** Das Image aus `build` wird im E2E getestet und in P3b publiziert. In A müsste man das Image für den Publish noch einmal bauen.
3. **P3b und P4 lassen sich einfach anhängen** (neuer Job mit `needs: [e2e]`).
4. 40 s mehr pro PR sind für uns akzeptabel. GitHub Actions ist für öffentliche Repositories kostenlos.

Variante A bleibt als manuell startbarer Workflow im Repo, damit der Vergleich nachvollziehbar bleibt.

---

## 6. Kopplung an die Branching-Strategie (D2)

```mermaid
flowchart LR
    F[feature/… push] -->|kein Lauf| F
    F --> PR[Pull Request auf main] -->|CI läuft| C{alle 7 Checks grün?}
    C -->|nein| X[Merge gesperrt]
    C -->|ja| M[Merge in main] -->|CI läuft erneut| OK[main bleibt grün]
```

| Event | Läuft CI? | Warum |
|---|---|---|
| Push auf Arbeitsbranch (`feature/…`, `fix/…`, `docs/…`) | nein | spart doppelte Läufe. Geprüft wird, sobald ein PR offen ist |
| Pull Request auf `main` (öffnen, neuer Push) | **ja** | Hauptkontrolle vor dem Merge |
| Push auf `main` (= nach dem Merge) | **ja** | prüft das Merge-Ergebnis, Grundlage für P3b/P4 |
| `workflow_dispatch` | ja, manuell | Lehrperson oder Team kann jederzeit starten |

**Branch Protection auf `main`:** Ein Merge ist nur möglich, wenn alle 7 Jobs von Variante B grün sind. Es sind bewusst **alle** Jobs als Pflicht gesetzt: Ein übersprungener Pflicht-Check gilt bei GitHub als bestanden. Wäre nur `E2E` Pflicht und `Lint + Unit` rot, würde E2E übersprungen und der Merge wäre trotzdem möglich. Ein Review ist nicht Pflicht (D3).

Doku-PRs lösen die CI ebenfalls aus (kein `paths`-Filter). Mit Filter würden die Pflicht-Checks bei reinen Doku-PRs nie starten, und der Merge bliebe gesperrt.

---

## 7. Lokal dasselbe ausführen

```text
cd Code/airport-service
pip install -r requirements-dev.txt
ruff check .
pytest -m "not integration"
pytest -m integration                     # SQLite, oder mit TEST_DATABASE_URL gegen PostgreSQL

docker compose -f Code/docker-compose.yml up -d --build --wait
E2E_AIRPORT_URL=http://localhost:8001 E2E_FLIGHT_URL=http://localhost:8002 pytest Code/e2e
docker compose -f Code/docker-compose.yml down -v
```

---

## 8. Vorbereitung Fachgespräch FG3 (Woche 6)

| Frage | Kurzantwort |
|---|---|
| Eine Änderung durch die Pipeline verfolgen | Branch → PR → Lint+Unit pro Dienst → parallel Integration (PostgreSQL) und Build Image → E2E mit genau diesen Images → alle grün → Merge → CI läuft auf `main` noch einmal. |
| Warum diese Jobstruktur? | Status pro Dienst und Stufe, das getestete Image ist das ausgelieferte, P3b wird ein Job mehr. Dafür ~40 s langsamer als ein einzelner Job (gemessen). |
| Warum diese Trigger? | GitHub Flow: geprüft wird beim PR (vor dem Merge) und auf `main` (danach). Push auf Feature-Branches nicht, sonst laufen PR und Push doppelt. |
| Was passiert bei einem roten Unit Test? | Job rot → Integration, Build und E2E übersprungen → kein Image → Merge gesperrt. Der andere Dienst läuft trotzdem durch (`fail-fast: false`). |
| Fehlerursache im Log finden | Job mit rotem Kreuz öffnen → Schritt „Unit Tests“ → Zeile `FAILED …` zeigt den Test, `E assert 201 == 200` zeigt erwartet vs. tatsächlich → entscheiden: ist der Code oder der Test falsch? |
| Warum alle Jobs als Pflicht-Check? | Übersprungene Pflicht-Checks gelten als bestanden. |

---

## KI-Nachweis

| | |
|---|---|
| **Auftrag** | P3 – Continuous Integration (#15) |
| **KI-Tool** | Claude (Anthropic) in Claude Code |
| **Zweck** | Pipeline-Entwurf für beide Varianten, Pipeline-Review, Auswertung der Läufe |
| **Promptauszug** | „P3 starten“, nach den Vorgaben im Auftrag P3 (zwei Varianten, gleiche Kriterien, Läufe als Beleg) und dem Transfer aus T3 (GitHub Flow, Monorepo, GHCR). |
| **Geprüfte KI-Aussage 1** | „Parallele Jobs machen die Pipeline schneller.“ → **durch Messung widerlegt** (Kapitel 5): A Ø 63 s, B Ø 100 s. Die Wahl von B wird deshalb mit Nachvollziehbarkeit und Build-once begründet, nicht mit der Laufzeit. |
| **Geprüfte KI-Aussage 2** | „Nur den letzten Job als Pflicht-Check zu setzen reicht nicht, weil übersprungene Checks als bestanden gelten.“ → Gegen die [GitHub-Doku zu Required Status Checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks) geprüft: „Successful check statuses are success, skipped, and neutral“. Dieselbe Seite bestätigt, dass ein per Pfadfilter übersprungener Workflow den Merge blockiert (Kapitel 6). Im Demo-Lauf wurde E2E bei rotem Unit Test tatsächlich **skipped**. Deshalb sind alle 7 Jobs Pflicht. |
| **Geänderte Pipeline-Stelle** | `docker-compose.yml`: Healthchecks für beide Dienste ergänzt und `flight-service` wartet auf `service_healthy`. Ohne Healthcheck würde `up --wait` nur auf „Container läuft“ warten, nicht auf „API antwortet“. Lokal und in allen 6 Läufen geprüft. |
| **Validierung** | 6 grüne Läufe (3 je Variante), 1 absichtlich roter Lauf je Variante. Integrationstests lokal zusätzlich gegen PostgreSQL 17 aus docker compose (4 + 3 passed). |
| **Eigene Entscheidung** | Silvan: P3 starten, kein Pflicht-Review (D3). Die Wahl von Variante B ist ein Vorschlag der KI auf Basis der Messung. Silvan muss sie im FG3 begründen können (Kapitel 8). |
