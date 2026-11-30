# D2 – Branching-Strategie und Semantic Versioning

> Issue [#6](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/issues/6) · Fassung 1 vom 30.11.2026 · wird mit P3 (CI) und P4 (CD) überarbeitet.
> Grundlage: [T3 – Continuous Integration und Versionsstrategien](../Theorie/T3_Continuous_Integration.md).

## In 30 Sekunden

- `main` ist immer lauffähig. Gearbeitet wird auf kurzen Branches, eine Aufgabe pro Branch.
- Jede Änderung kommt über einen **Pull Request** nach `main`.
- Jeder Dienst hat seine **eigene Version** (`MAJOR.MINOR.PATCH`), aktuell beide `0.1.0`.

---

## 1. Strategie: GitHub Flow

Wir verwenden **GitHub Flow**: ein langlebiger Branch (`main`) und kurzlebige Arbeitsbranches. Warum nicht Git Flow?

| | GitHub Flow (gewählt) | Git Flow |
|---|---|---|
| Langlebige Branches | nur `main` | `main` und `develop` |
| Passt zu CI (T3) | ja, kleine Änderungen landen schnell in `main` | weniger, grosse Merges selten |
| Aufwand für kleines Team | gering | Release- und Hotfix-Branches nötig |
| Mehrere Versionen gleichzeitig pflegen | nicht vorgesehen, brauchen wir nicht | möglich |

Wir haben nur eine produktive Version pro Dienst und wollen mit CI oft integrieren. Deshalb reicht GitHub Flow.

Beispielablauf (die Nummern ab #32 sind zur Illustration):

```mermaid
gitGraph
    commit id: "0.1.0"
    branch feature/15-ci-airport
    checkout feature/15-ci-airport
    commit id: "ci: Workflow"
    commit id: "test: Integration"
    checkout main
    merge feature/15-ci-airport id: "PR #32"
    branch fix/40-utc-zeit
    checkout fix/40-utc-zeit
    commit id: "fix: UTC"
    checkout main
    merge fix/40-utc-zeit id: "PR #41" tag: "airport-service/v0.1.1"
```

## 2. Branch-Typen und Namenskonvention

Schema: `<typ>/<issue-nummer>-<kurzer-name>` (klein, Wörter mit `-`, keine Umlaute).

| Typ | Wofür | Beispiel aus dem Projekt |
|---|---|---|
| `feature/` | neue Funktion, User Story | `feature/3-flug-erfassen` |
| `fix/` | Fehlerbehebung | `fix/40-utc-zeit` |
| `docs/` | Dokumentation (P- und D-Aufträge) | `docs/14-p2-applikation-v1` |
| `theorie/` | Theorieaufträge T1–T4 | `theorie/t3-continuous-integration` |
| `ci/` | Pipeline, Docker, Deployment (ab P3) | `ci/15-pipeline` |

Die Issue-Nummer verbindet Branch, Kanban-Karte und PR. Im PR steht `Closes #<nr>`, damit GitHub das Issue beim Merge schliesst.

## 3. Erlaubte Merge-Wege

| Von | Nach | Erlaubt? |
|---|---|---|
| Arbeitsbranch | `main` | **ja, nur über Pull Request** |
| Arbeitsbranch | anderer Arbeitsbranch | nur wenn er darauf aufbaut (z. B. US-02 auf US-01), dann zuerst den Basis-PR mergen |
| direkt auf `main` pushen | – | **nein** |
| `main` | Arbeitsbranch | ja, um einen Branch zu aktualisieren (`git merge main`) |

Merge-Art: **Merge-Commit** über den PR-Button. So bleibt im Verlauf sichtbar, welcher PR welche Commits gebracht hat. Bedingungen für den Merge stehen in [D3](D3-Meetings-und-Arbeitsprozesse.md#4-pull-request-und-review) (Checkliste, Tests grün, ab P3 CI grün).

## 4. Ablauf an einem Beispiel

US-03 „Flug erfassen“ (#3):

```text
git switch main && git pull
git switch -c feature/3-flug-erfassen
# programmieren, testen
pytest -v && ruff check .
git commit -m "feat(flight): US-03 Flug erfassen (POST /flights)"
git push -u origin feature/3-flug-erfassen
# auf GitHub: Pull Request "Closes #3", Checkliste abhaken, mergen
```

Commit-Nachrichten nach [Conventional Commits](https://www.conventionalcommits.org/de/v1.0.0/): `feat`, `fix`, `docs`, `test`, `ci`, `refactor`. Der Typ zeigt direkt, welche Versionsstelle steigt (siehe unten).

---

## 5. Semantic Versioning

Format `MAJOR.MINOR.PATCH` nach [semver.org](https://semver.org/lang/de/).

| Stelle | Steigt bei | Commit-Typ | Beispiel |
|---|---|---|---|
| **MAJOR** | inkompatibler API-Änderung (Feld umbenannt, Endpoint entfernt) | `feat!` / `BREAKING CHANGE` | 1.4.2 → **2.0.0** |
| **MINOR** | neuer Funktion, die alte Clients nicht stört (neuer Endpoint) | `feat` | 1.4.2 → **1.5.0** |
| **PATCH** | Fehlerbehebung ohne neue Funktion | `fix` | 1.4.2 → **1.4.3** |

Steigt eine Stelle, werden alle Stellen rechts davon auf 0 gesetzt. `docs`, `test` und `ci` ändern die Version nicht.

### Regeln für unser Projekt

- **Eine Version pro Dienst.** Flughafenservice und Flugservice werden getrennt geändert und deployt. Die Version steht in `Code/<dienst>/app/__init__.py` (`__version__`) und wird über `GET /health` ausgegeben.
- **Phase 0.x:** Solange wir nicht deployt haben, gilt die API als nicht stabil. Eine inkompatible Änderung erhöht dann MINOR statt MAJOR (erlaubt laut semver.org, Punkt 4).
- **1.0.0** vergeben wir, wenn der Dienst in P4 auf Production läuft und die API stabil ist.
- **Git-Tag pro Release:** `<dienst>/v<version>`, z. B. `airport-service/v0.1.0`. Getaggt wird nur auf `main` nach dem Merge.
- Ab P3b bekommt das Docker-Image denselben Tag (z. B. `ghcr.io/…/airport-service:0.1.0`). So weiss man bei einem Rollback (P4) genau, welche Version vorher lief.

### Zusammenhang Branching ↔ Version

```mermaid
flowchart LR
    F[feature/… gemergt] -->|feat| MI[MINOR +1]
    X[fix/… gemergt] -->|fix| PA[PATCH +1]
    B[Breaking Change] -->|ab 1.0.0| MA[MAJOR +1]
    MI --> T[__version__ anpassen<br/>Tag auf main]
    PA --> T
    MA --> T
```

Die Version wird im selben PR erhöht, der die Änderung bringt. Nach dem Merge wird `main` getaggt.

### Aktueller Stand

| Dienst | Version | Tag | Inhalt |
|---|---|---|---|
| airport-service | 0.1.0 | `airport-service/v0.1.0` | US-01, US-02, `/health` |
| flight-service | 0.1.0 | `flight-service/v0.1.0` | US-03, `/health` |

## 6. Einstieg für neue Teammitglieder

1. `git clone`, dann pro Dienst `README.md` in `Code/<dienst>/` befolgen (venv, `pytest`).
2. Karte im [Kanban](https://github.com/users/SilvanHahnTBZ/projects/1) nehmen, auf In Progress setzen.
3. Branch nach Schema aus Kapitel 2 erstellen.
4. PR mit `Closes #<nr>` öffnen, Checkliste aus D3 abhaken, mergen.

## 7. CI-Kopplung (seit P3, 30.11.2026)

- Die CI ([`ci.yml`](../.github/workflows/ci.yml)) läuft bei jedem **Pull Request auf `main`** und bei jedem **Push auf `main`** (nach dem Merge), nicht beim Push auf Arbeitsbranches.
- **Branch Protection auf `main`:** Merge nur, wenn alle 7 CI-Jobs grün sind. Direkte Pushes auf `main` sind damit für normale Mitglieder gesperrt. Ein Review ist nicht Pflicht (D3).
- Details und Begründung: [P3 – Continuous Integration](P3-Continuous-Integration.md#6-kopplung-an-die-branching-strategie-d2).

## 8. Releases und Registry (seit P3b, 30.11.2026)

- Push auf `main` → Images `:main` und `:sha-<commit>` in GHCR.
- Git-Tag `<dienst>/v<x.y.z>` → CI testet erneut und publiziert `:<x.y.z>`, `:<x.y>` und `:sha-<commit>`. Der Tag muss zu `__version__` passen, sonst bricht die Pipeline ab.
- Details: [P3b – Artefakt-Repository](P3b-Artefakt-Repository.md#3-namenskonvention-und-versionierung).

## Geplante Anpassungen

- **P4:** `main` wird automatisch auf Staging deployt, Release-Tags mit Freigabe auf Production.
