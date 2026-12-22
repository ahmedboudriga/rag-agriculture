#!/usr/bin/env bash
# Évaluation finale sur le TEST : 3 configurations x 3 exécutions (graines 1, 2, 3, température 0,3).
# À lancer UNE fois, après le gel (protocole signé dans docs/protocole_evaluation_finale.md).
# En cas d'arrêt (Ollama coupé, etc.), relancez le script : les questions déjà traitées sont reprises.
set -u
cd "$(dirname "$0")"
for seed in 1 2 3; do
  python -m src.generation.run --split test --final --prompt llm_seul_v2 --temperature 0.3 --seed $seed
  python -m src.generation.run --split test --final --prompt v2.1 --retriever bm25 --temperature 0.3 --seed $seed
  python -m src.generation.run --split test --final --prompt v2.1 --retriever hybrid --temperature 0.3 --seed $seed
done
echo "terminé : $(date)"