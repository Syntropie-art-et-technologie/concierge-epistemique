"""Adaptateur API Gemini.

La clé se lit dans la variable d'environnement GEMINI_API_KEY —
jamais dans le code, jamais dans un fichier du dépôt. Sans clé,
l'adaptateur rend None et le moteur déterministe prend le relais :
le prototype fonctionne et se teste hors ligne. Le modèle par défaut
est un modèle léger, selon le protocole d'optimisation de l'énergie
de Syntropie (routage fort/léger, préfixe stable lu en cache).
"""

from __future__ import annotations

import json
import os
import urllib.request

from .prompts import PROMPTS

URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{modele}:generateContent"
)
MODELE_DEFAUT = "gemini-2.5-flash"


def cle_depuis_environnement() -> str | None:
    cle = os.environ.get("GEMINI_API_KEY", "").strip()
    return cle or None


def construire_charge(question: str, mode: str, passages: list[str]) -> dict:
    contexte = "\n\n".join(f"[Passage {i + 1}] {p}" for i, p in enumerate(passages))
    return {
        "system_instruction": {"parts": [{"text": PROMPTS[mode]}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": f"Passages du corpus :\n{contexte}\n\nQuestion : {question}"}
                ],
            }
        ],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 900},
    }


def reponse_gemini(
    question: str,
    mode: str,
    passages: list[str],
    cle: str | None = None,
    modele: str = MODELE_DEFAUT,
    ouvreur=None,
) -> str | None:
    """Renvoie la réponse du modèle, ou None sans clé ou en cas d'échec.

    `ouvreur` est injectable pour les tests (aucun appel réseau).
    """
    cle = cle if cle is not None else cle_depuis_environnement()
    if not cle:
        return None
    charge = construire_charge(question, mode, passages)
    requete = urllib.request.Request(
        URL.format(modele=modele),
        data=json.dumps(charge).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": cle,
        },
        method="POST",
    )
    ouvrir = ouvreur or urllib.request.urlopen
    try:
        with ouvrir(requete, timeout=30) as reponse:
            donnees = json.loads(reponse.read().decode("utf-8"))
    except Exception:
        return None
    try:
        parties = donnees["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parties).strip() or None
    except (KeyError, IndexError, TypeError):
        return None
