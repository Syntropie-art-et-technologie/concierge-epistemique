#!/usr/bin/env python3
"""Interface en ligne de commande du concierge épistémique.

Exemples :
    python3 cli.py ask "Qu'est-ce que l'énergie morphique ?"
    python3 cli.py ask "Que propose l'offre ATLAS ?" --mode offres
    python3 cli.py prequalifier          (séquence guidée, fiche M05)
    python3 cli.py ask "..." --gemini     (enrichit via l'API si la clé est présente)

Sans clé API, le moteur déterministe répond depuis le corpus, hors ligne.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from concierge import Concierge, Corpus, Prequalification  # noqa: E402
from concierge.gemini import reponse_gemini  # noqa: E402
from concierge.journal import enregistrer  # noqa: E402

RACINE = Path(__file__).resolve().parent
CORPUS_DEFAUT = RACINE / "data" / "connaissances.json"
JOURNAL_DEFAUT = RACINE / "data" / "journal-conversations.jsonl"


def main(argv: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description="Concierge épistémique de Syntropie")
    parseur.add_argument("--corpus", default=str(CORPUS_DEFAUT))
    parseur.add_argument("--journal", default=str(JOURNAL_DEFAUT))
    parseur.add_argument(
        "--consentement",
        action="store_true",
        help="Consentement à la journalisation complète (défaut : compteur anonyme)",
    )
    sous = parseur.add_subparsers(dest="commande", required=True)

    p_ask = sous.add_parser("ask", help="Poser une question au corpus")
    p_ask.add_argument("question")
    p_ask.add_argument("--mode", default="auto")
    p_ask.add_argument(
        "--gemini",
        action="store_true",
        help="Enrichir la réponse via l'API Gemini si GEMINI_API_KEY est présente",
    )
    sous.add_parser("prequalifier", help="Conduire la pré-qualification ATLAS guidée")

    args = parseur.parse_args(argv)
    corpus = Corpus.depuis_json(args.corpus)
    concierge = Concierge(corpus)

    if args.commande == "prequalifier":
        sequence = Prequalification()
        print(sequence.question_courante())
        while not sequence.terminee:
            try:
                reponse = input("> ")
            except EOFError:
                break
            print(sequence.recevoir(reponse))
        print()
        print(sequence.fiche())
        return 0

    resultat = concierge.repondre(args.question, mode=args.mode)
    texte = resultat["reponse"]
    if args.gemini and not resultat["hors_corpus"]:
        passages = [
            u.texte for u, _ in corpus.rechercher(args.question, top_k=3)
        ]
        enrichie = reponse_gemini(args.question, resultat["mode"], passages)
        if enrichie:
            texte = enrichie + "\n\nSources : " + " ; ".join(resultat["citations"]) + "."
    print(texte)
    enregistrer(args.journal, args.question, texte, resultat["mode"], args.consentement)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
