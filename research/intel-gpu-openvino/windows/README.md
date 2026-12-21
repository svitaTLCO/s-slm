# llama.cpp Vulkan server — qwen3.5:4b su Iris Xe

Server di inferenza nativo Windows (GPU Intel Iris Xe via Vulkan), per
confrontare lo stesso modello GGUF del benchmark Ollama (Q4_K_M, identico
blob) servito su GPU invece di CPU.

## Cos'è dentro

- `bin/`          — build llama.cpp **b13373** (nightly 2026-12-16), variante win-vulkan-x64
- `models/`       — `qwen3.5-4b-q4_k_m.gguf` (2.5 GiB), **identico** al modello del
                    benchmark Ollama (estratto dal volume `jev-local-ollama`)
- `start-server.bat` — avvia `llama-server.exe` su **http://127.0.0.1:8005**
- `run-test.bat`     — esegue l'A/B test su `normalize_ascii_slug` (4 casi:
                        direct/guided × thinking off/on) e salva i risultati in
                        `results/`
- `stop-server.bat`  — ferma il server

## Come si usa (tutto da Windows)

1. `start-server.bat`  → lascia la finestra aperta. Verifica che nelle prime
   righe compaia `vulkan` / `offloaded N layers to GPU` (conferma GPU).
   Se parte in CPU (messa `no offloaded`) qualcosa non va: fermalo e segnalami.
2. `run-test.bat`      → 4 generazioni (direct/guided × thinking off/on),
   ~1-4 minuti. Scrive in `results/`:
   - `models.json`        (modello servito)
   - `direct-notalk.json` / `direct-talk.json` /
     `guided-notalk.json` / `guided-talk.json` (risposte API integrali:
     usage, tok/s via timing, reasoning)
   - `<case>.py`          (solo il codice generato)
   - `meta.json`          (prompt esatti + timestamp, per verifica)
3. Dai un fischio qui (WSL): io leggo `results/`, eseguo l'oracle sandbox
   reale (stessi test del benchmark) su ogni candidato e ti passo il quadro.

## Note

- Il server è solo su 127.0.0.1 di Windows; **non** è raggiungibile da WSL
  (rete isolata), per questo il test gira su Windows e i file escono in
  `results/` (cartella condivisa, leggibile da WSL a
  `/mnt/c/progetti/llama-server-iris/results`).
- Nessun altro software va installato: usa `llama-server.exe` e PowerShell di
  stock.
- Il modello resta in RAM/VRAM finché il server è attivo (`stop-server.bat`
  per liberare).
