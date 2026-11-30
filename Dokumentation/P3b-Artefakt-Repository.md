# P3b – Artefakt-Repository

> Issue [#16](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/issues/16) · Stand 30.11.2026 · erweitert [P3 – Continuous Integration](P3-Continuous-Integration.md)

## In 30 Sekunden

Nach jedem Merge auf `main` publiziert die CI das **getestete Docker-Image** jedes Dienstes in die **GitHub Container Registry (GHCR)**:

```text
ghcr.io/silvanhahntbz/m324-airport-service:main          ← neuester Stand von main
ghcr.io/silvanhahntbz/m324-airport-service:sha-421b2bf   ← genau dieser Commit
ghcr.io/silvanhahntbz/m324-airport-service:0.1.0         ← Release (über Git-Tag airport-service/v0.1.0)
```

Publiziert wird nur, wenn Lint, Unit, Integration, Build und E2E grün sind, und **nie** aus einem Pull Request.

| Dienst | Registry-Seite |
|---|---|
| Flughafenservice | [m324-airport-service](https://github.com/users/SilvanHahnTBZ/packages/container/package/m324-airport-service) |
| Flugservice | [m324-flight-service](https://github.com/users/SilvanHahnTBZ/packages/container/package/m324-flight-service) |

---

## 1. Sourcecode, Build-Artefakt, Deployment-Artefakt

| | Was ist es bei uns? | Wo liegt es? |
|---|---|---|
| **Sourcecode** | Python-Code, Tests, Dockerfile | Git-Repository |
| **Build-Artefakt** | Docker-Image als `.tar`, das der Job `build` erzeugt und an `e2e` weitergibt | GitHub-Actions-Artefakt, 3 Tage, nur innerhalb eines Laufs |
| **Deployment-Artefakt** | dasselbe Image, versioniert und zentral abgelegt | GHCR, dauerhaft, von überall per `docker pull` |

Warum zentral und versioniert? Staging und Production (P4) sollen **dasselbe, bereits getestete Image** verwenden, ohne es neu zu bauen. Ein neuer Build könnte andere Paketversionen ziehen. Mit Versionen kann man bei einem Fehler auf ein älteres Image zurückgehen (Rollback, T4).

## 2. Wahl von Artefakt-Typ und Registry

**Artefakt-Typ: Container-Image.** Unsere Dienste brauchen Python, Abhängigkeiten und einen Startbefehl (uvicorn). Das Image enthält alles und läuft überall gleich. Ein Python-Paket (Wheel auf PyPI) wäre nur ein Build-Artefakt: Für ein Deployment bräuchte es zusätzlich eine passende Python-Umgebung.

| Kriterium | **GHCR (gewählt)** | Docker Hub | GitLab Container Registry |
|---|---|---|---|
| Gleiche Plattform wie Repo und CI | ja | nein | nein |
| Anmeldung aus der CI | `GITHUB_TOKEN`, **kein eigenes Secret nötig** | Access Token als Repository-Secret | CI-Job-Token nur in GitLab-CI |
| Verknüpfung Image ↔ Repo/Commit | automatisch über Label `org.opencontainers.image.source` | manuell | – |
| Kosten öffentliches Projekt | gratis | gratis, Pull-Limits für anonyme Nutzer | gratis |
| Zugriff für Lehrperson | öffentlich lesbar, Rechte über das Repo | eigener Account nötig | anderes Konto nötig |

Entscheid: **GHCR**. Repo, CI und Registry liegen an einem Ort. Es muss kein langlebiges Passwort als Secret gespeichert werden, und die Images sind direkt mit Repo und Commit verknüpft.

Quellen: [GitHub Docs – Working with the Container registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry), [Publishing Docker images](https://docs.github.com/en/actions/use-cases-and-examples/publishing-packages/publishing-docker-images), [OCI Image Annotations](https://github.com/opencontainers/image-spec/blob/main/annotations.md).

## 3. Namenskonvention und Versionierung

**Image-Name:** `ghcr.io/<owner>/m324-<dienst>`, alles klein geschrieben (GHCR verlangt Kleinbuchstaben). Das Präfix `m324-` verhindert Verwechslungen mit anderen Paketen im selben Konto.

| Auslöser | Tags | Ändert sich? | Wofür |
|---|---|---|---|
| Push auf `main` (nach Merge) | `main`, `sha-<7 Zeichen>` | `main` wandert mit, `sha-…` nie | Staging (P4), Nachverfolgung |
| Git-Tag `<dienst>/v<x.y.z>` (D2) | `<x.y.z>`, `<x.y>`, `sha-<7>` | `x.y.z` nie, `x.y` zeigt auf den neuesten Patch | Production (P4), Rollback |
| Pull Request | – (nichts) | – | – |

Regeln:
- Die Version kommt aus `app/__init__.py` (`__version__`, D2). Bei einem Release-Tag prüft die Pipeline, dass Tag und `__version__` übereinstimmen. Sonst bricht sie mit `::error::Tag … passt nicht zu __version__` ab.
- Ein Release-Tag publiziert nur den Dienst, zu dem er gehört (`airport-service/v…` → nur Flughafenservice).
- Ein SemVer-Tag (`0.1.0`) wird **nie überschrieben**. Für eine Korrektur gibt es eine neue Version (`0.1.1`).
- Jedes Image trägt die Labels `org.opencontainers.image.version`, `…revision` (Commit) und `…source` (Repo). So weiss man auch ohne Tag, woher es kommt.

## 4. Pipeline-Integration

```mermaid
flowchart LR
    LU[Lint + Unit] --> I[Integration]
    LU --> B[Build Image<br/>.tar-Artefakt]
    I --> E[E2E mit diesem Image]
    B --> E
    E -->|nur push main / Tag| P[Publish GHCR<br/>docker load → tag → push]
    E -.->|Pull Request| X[kein Publish]
```

Der Job `publish` in [`ci.yml`](../.github/workflows/ci.yml):

1. `needs: e2e`: Er startet nur, wenn alle Build- und Testjobs grün sind.
2. `if: github.event_name == 'push'`: Bei Pull Requests wird er übersprungen.
3. Er lädt **das Image-Artefakt aus `build`**, also genau das Image, das E2E getestet hat. Es wird nicht neu gebaut.
4. Er setzt die Tags nach Kapitel 3, pusht und schreibt Tags, Digest und Commit in die Job-Zusammenfassung.

`concurrency` bricht auf `main` und bei Tags keine laufende Pipeline mehr ab. Sonst könnte für einen Commit das Image fehlen.

## 5. Zugriff, Rechte und Secrets

| Thema | Lösung |
|---|---|
| Anmeldung an GHCR in der CI | automatisches `GITHUB_TOKEN`, gilt nur für die Dauer des Jobs. **Kein Passwort oder Token gespeichert.** |
| Schreibrecht | `permissions: packages: write` nur im Job `publish`. Alle anderen Jobs haben nur `contents: read` |
| Pull Requests | publizieren nie. Code aus einem PR kann nicht ins Registry schreiben |
| Lesen | Images sind öffentlich, `docker pull` ohne Login (Lehrperson, Staging-Server) |
| Wer darf Releases auslösen? | wer im Repo Tags pushen darf (Schreibrecht). Die Branch Protection auf `main` sorgt dafür, dass nur getesteter Code dort landet |
| DB-Passwörter | nicht im Image. Sie kommen zur Laufzeit als Umgebungsvariable (lokal `docker-compose.yml`, in P4 aus GitHub Environment Secrets) |
| Lokale Anmeldung (falls nötig) | `docker login ghcr.io` mit persönlichem Token mit Scope `write:packages`. Nie ins Repo committen |

## 6. Nachweis

**Pipeline-Lauf auf `main`** ([Lauf 46381102121](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46381102121), Commit `421b2bf`):

```text
Publizieren: true, Tags: ghcr.io/silvanhahntbz/m324-airport-service:main,ghcr.io/silvanhahntbz/m324-airport-service:sha-421b2bf
Publiziert: ghcr.io/silvanhahntbz/m324-airport-service:main ghcr.io/silvanhahntbz/m324-airport-service:sha-421b2bf
Publizieren: true, Tags: ghcr.io/silvanhahntbz/m324-flight-service:main,ghcr.io/silvanhahntbz/m324-flight-service:sha-421b2bf
Publiziert: ghcr.io/silvanhahntbz/m324-flight-service:main ghcr.io/silvanhahntbz/m324-flight-service:sha-421b2bf
```

**Pull ohne Login und Zuordnung zu Version und Commit** (lokal, 30.11.2026):

```text
docker pull ghcr.io/silvanhahntbz/m324-airport-service:main
→ Status: Downloaded newer image
docker image inspect … --format "{{json .Config.Labels}}"
→ "org.opencontainers.image.version":"0.1.0"
  "org.opencontainers.image.revision":"421b2bf853c6e5116d03c5ca22532950eec3a49c"
  "org.opencontainers.image.source":"https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1"
Digest airport-service: sha256:96e955d351e20826bf3d9bed2f2ea9e877e15c137a6776d2a1667e5c89196fd0
Digest flight-service:  sha256:7f60381491d413b49e3afad00adc52362ebea3d297cbf22ffe8142f2fffb31a6
```

**Pull Request publiziert nicht** (PR #35): Job `Publish GHCR` = *skipped*, alle anderen Jobs grün.

**Publizierte Images laufen** (Vorbereitung P4, lokal):

```text
docker compose -f Code/docker-compose.yml -f Code/docker-compose.release.yml up -d --no-build --wait
airport-service  ghcr.io/silvanhahntbz/m324-airport-service:main  Up (healthy)
flight-service   ghcr.io/silvanhahntbz/m324-flight-service:main   Up (healthy)
pytest Code/e2e  → 1 passed
```

**Release `0.1.0`** ([Lauf airport](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46382612218), [Lauf flight](https://github.com/SilvanHahnTBZ/M324-devops-gruppenprojekt-G1/actions/runs/46382611244), Commit `916eabd`):

```text
Tag airport-service/v0.1.0:
  Publiziert: …/m324-airport-service:0.1.0 …:0.1 …:sha-916eabd (sha256:64f95445…6228201)
  flight-service: Publizieren: false   ← Tag betrifft den anderen Dienst
Tag flight-service/v0.1.0:
  Publiziert: …/m324-flight-service:0.1.0 …:0.1 …:sha-916eabd (sha256:7f046f3b…f127505)

AIRPORT_SERVICE_VERSION=0.1.0 FLIGHT_SERVICE_VERSION=0.1.0 docker compose … up --no-build --wait
  beide Dienste healthy, pytest Code/e2e → 1 passed
```

Der Digest von `:0.1.0` ist identisch mit `:main` und `:sha-916eabd` aus dem Merge-Lauf. Es ist also bitgenau dasselbe Image, nur mit zusätzlichem Namen.

Hinweis zur Historie: Die Tags `*/v0.1.0` wurden in D2 gesetzt, bevor es die CI gab. Sie zeigten auf einen Commit ohne Workflow und hatten deshalb nie ein Image ausgelöst. Silvan hat am 30.11.2026 entschieden, sie auf `916eabd` zu verschieben. Das war vertretbar, weil der App-Code seither unverändert ist (`git diff` auf `app/`, Dockerfile und requirements leer) und unter `0.1.0` noch nie etwas publiziert war. Ab jetzt gilt: Release-Tags werden nie mehr verschoben (Kapitel 3).

## 7. Verwendung in P4 (Deployment und Release)

[`Code/docker-compose.release.yml`](../Code/docker-compose.release.yml) ersetzt die lokal gebauten Images durch die aus GHCR:

```text
# Staging: immer der neueste getestete Stand von main
docker compose -f docker-compose.yml -f docker-compose.release.yml up -d --no-build --wait

# Production: feste Version
AIRPORT_SERVICE_VERSION=0.2.0 FLIGHT_SERVICE_VERSION=0.2.0 docker compose … up -d --no-build --wait

# Rollback: vorherige Version starten
AIRPORT_SERVICE_VERSION=0.1.0 docker compose … up -d --no-build --wait
```

Release-Ablauf (D2):

```text
1. PR erhöht __version__ (z. B. 0.1.0 → 0.2.0), CI grün, Merge
2. git tag -a airport-service/v0.2.0 -m "…" && git push origin airport-service/v0.2.0
3. CI testet den Tag-Commit erneut und publiziert :0.2.0, :0.2 und :sha-…
4. P4: Deployment-Job zieht genau diesen Tag. Server brauchen nur Lesezugriff, kein Token
```

Geplant für P4: In Production per Digest (`…@sha256:…`) statt per Tag deployen. Ein Digest kann sich nie ändern.

---

## 8. Vorbereitung Fachgespräch FG3 (Woche 6)

| Frage | Kurzantwort |
|---|---|
| Artefakt zeigen, Zuordnung zu Version und Commit | Registry-Seite öffnen → Tag `sha-421b2bf` = Commit `421b2bf`. Labels `version` = 0.1.0, `revision` = voller Commit-Hash. |
| Warum hängt Publish von Build und Tests ab? | `needs: e2e`, und e2e braucht integration und build. Ist irgendetwas rot, wird Publish übersprungen. Ins Registry kommt nur getestete Software. |
| Warum nicht neu bauen beim Publish? | Publiziert wird das `.tar` aus `build`, das E2E getestet hat (Build once). Ein neuer Build wäre ungetestet. |
| Wie wird es in P4 verwendet, ohne Secrets offenzulegen? | Server ziehen öffentliche Images ohne Login, DB-Passwörter kommen aus Environment Secrets als Umgebungsvariable. Die CI nutzt nur das kurzlebige `GITHUB_TOKEN`. |
| Warum publiziert ein PR nicht? | Ungeprüfter Code soll nie ein Artefakt werden, und PR-Code bekommt kein Schreibrecht. |

---

## KI-Nachweis

| | |
|---|---|
| **Auftrag** | P3b – Artefakt-Repository (#16) |
| **KI-Tool** | Claude (Anthropic) in Claude Code |
| **Promptauszug** | „P3b starten“, nach dem Auftrag P3b (7 Mindestpunkte) und dem Transfer aus T3/T4 (GHCR, Rollback über vorherigen Image-Tag) |
| **KI-Hinweis** | Den ersten `RepoDigest` des Images als Nachweis ausgeben. |
| **Geprüfte Stelle** | Log des Publish-Jobs im Lauf 46381102121 |
| **Resultat** | Fehler gefunden: Ausgegeben wurde `m324/airport-service@sha256:…`, weil das geladene Image mehrere RepoDigests hat. Korrigiert auf den Eintrag mit `ghcr.io/`. Der Digest selbst stimmt mit dem lokalen `docker pull` überein. |
| **Weitere Prüfung** | Behauptung „Images von GHCR sind über das Label mit dem öffentlichen Repo verknüpft und damit öffentlich“ → mit anonymem `docker pull` nach `docker logout` geprüft: funktioniert. |
| **Eigene Schlussfolgerung** | GHCR gewählt (Vorschlag der KI, Kapitel 2). Silvan hat entschieden, die alten `v0.1.0`-Tags zu verschieben statt bis zum nächsten Release zu warten (Kapitel 6). |
