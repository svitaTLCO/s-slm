# Rinomina jev-skill → s-slm (2026-12-15)

Sessione di rename completata. Nota per le sessioni future: tutto ciò che qui
è "fatto" non va rifatto; "aperto" è lo step successivo concordato.

## Decisione sul nome
- **s-SLM** = *supervised SLM swarm orchestration* (tagline da usare nel README).
- Scritto come `s-slm` in folder, repo, package e tag immagine (la `s` maiuscola
  mista al nome era stato il primo tentativo; rifiutata perché confusa con "SSL").
- Disponibilità verificata il 2026-12-15: PyPI `sslm` e `s-slm` liberi, GitHub
  senza omonimi rilevanti (solo substring-type: SSMate, SLM-Lab).
- Scartati per disponibilità: Phalanx, Shipyard, SwarmForge, Gatekeeper, Warden,
  Overseer, Muster, Gatehouse, Caliper, Foreman, Edict, Beacon, Sieve.

## Fatto
- Folder: `opensource/jev-skill` → `opensource/s-slm`.
- Repo GitHub: `svitaTLCO/jev-skill` → `svitaTLCO/s-slm` (nessun PR aperto al
  momento del rename; il vecchio URL redirizza).
- Riferimenti aggiornati (solo il rename, 7 file): `README.md`,
  `CONTRIBUTING.md`, `benchmarks/index.html`, `benchmarks/docker-compose.paired.yml`,
  `scripts/run_paired_benchmark.py`, `demo/docker-compose.yml`,
  `.agents/skills/typesafe-ai/README.md`. Incluso il tag del browser-sandbox:
  `jev-skill-browser-sandbox` → `s-slm-browser-sandbox` (compose + runner coerenti).
- Registro: riga in `~/progetti/PROGETTI.md` aggiornata; in `~/progetti/progetti.json`
  `path: "opensource/s-slm"` con `prev_id: "opensource/jev-skill"` preservato.
- Nessuna modifica ai contenuti di `codex-galene-swarm/` ("Jev" lì è un
  componente — provider, skill, gate — e resta).
- Nessuna modifica committata (working tree era già sporca per lavoro
  preesistente su `codex-galene-swarm/`, branch
  `feat/codex-galene-swarm-game-pilot`; i file di rename vi stanno dentro
  uncommittati, mescolati).

## Aperto (step concordato: renderlo agnostico dal modello)
1. Titolo e branding del README principale: "TypeSafe AI (Jev) & Local SLM
   Swarm" → declinare come progetto agnostico; Jev diventa *un* supervisore
   fra possibili, non l'identità del progetto. Usare la tagline s-SLM.
2. Decisioni di naming da prendere insieme al punto 1:
   - `scripts/jev_eval.py`, `scripts/jev_swarm.py` (e l'import
     `from scripts.jev_swarm import JevSwarm` nel README).
   - Variabili/flag `JEV_*` nei benchmark (`JEV_BENCHMARK_MODEL`,
     `JEV_BROWSER_SANDBOX_IMAGE`, …).
   - Nome del "gate" nel linguaggio pubblico: oggi "Jev Gate" — il candidato
     naturale neutro è *gate* (es. "supervisor gate"), da decidere.
   - Skill `.agents/skills/typesafe-ai/` e subagenti `@jev-judge` /
     `opencode/jev-latest` in `opencode.json`: restano o si generizzano.
3. Il paired corpus (9 task, frozen 2026-09-23, v2) e i suoi nomi interni non
   vanno tocccati retroattivamente: un eventuale cambio di nome del gate
   crea una versione di naming documentata, non riscrive la storia.

## Stato della ricerca (richiamo, dal README)
I numeri pubblicati sono artefatti di ricerca, non garanzie di prodotto;
la sintesi onesta sta in `references/jev_research_synthesis.md` e lo studio
paired WSL/Galene in `references/wsl_galene_paired_study_2026-09-21.md`.
