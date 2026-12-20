"""Journalisation des conversations vers la mémoire (M10).

Le consentement gouverne le contenu : avec consentement affiché et
accordé, l'échange est consigné en JSONL pour alimenter la mémoire
de l'organisme ; sans consentement, seul un compteur anonyme subsiste
— aucune donnée personnelle, aucune question, aucune réponse.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


def enregistrer(
    chemin: str | Path,
    question: str,
    reponse: str,
    mode: str,
    consentement: bool,
) -> dict:
    horodatage = datetime.now(timezone.utc).isoformat()
    if consentement:
        evenement = {
            "type": "echange",
            "horodatage": horodatage,
            "mode": mode,
            "question": question,
            "reponse": reponse,
        }
    else:
        evenement = {"type": "compteur", "horodatage": horodatage, "mode": mode}
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("a", encoding="utf-8") as flux:
        flux.write(json.dumps(evenement, ensure_ascii=False) + "\n")
    return evenement
