#!/usr/bin/env python3
"""Génère le pack de connaissances du concierge épistémique.

Découpe les fichiers vivants de Syntropie > IA en unités citables
(une unité par section de titre), chacune portant son mode, sa pièce
source et son texte. Le pack produit, `data/connaissances.json`,
alimente le moteur déterministe, le widget et la fonction serverless.

Usage :
    python3 scripts/generer_corpus.py [--racine ~/workspace/syntropie-contacts]
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

# (chemin relatif à la racine Syntropie > IA, mode par défaut)
SOURCES: tuple[tuple[str, str], ...] = (
    ("05 Concepts et recherche/concepts-cles-syntropie.md", "conceptuel"),
    ("05 Concepts et recherche/resume-philosophique-syntropie-ia.md", "conceptuel"),
    ("champs-tech/ingenierie-systemes-fusion-20-dec-2026.md", "offres"),
    ("03 Offres et commercial/donnees-systemes-fusion-20-dec-2026.md", "offres"),
    ("03 Offres et commercial/automatisation-2027-fonctions-methodes.md", "offres"),
    (
        "etudes-recherche-brendon/"
        "programme-recherche-creation-is-sciences-numeriques-donnees-fusion-20-dec-2026.md",
        "partenariats",
    ),
    ("systeme-remuneration-ia-articulations-marketing-20-dec-2026.md", "partenariats"),
)

# Sections de tenue interne : le bot reçoit la réalité publique de
# Syntropie, pas ses journaux de bord.
SECTIONS_ECARTEES = ("journal des étapes", "état d'avancement", "sources internes")

MINIMUM = 120  # caractères utiles par unité


def mode_depuis_titre(titre: str, defaut: str) -> str:
    bas = titre.lower()
    if "articulation" in bas or "partenariat" in bas or "monde" in bas:
        return "partenariats"
    if "offre" in bas or "méthode" in bas or "tarif" in bas:
        return "offres"
    return defaut


def decouper(texte: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, list[str]]] = []
    titre, lignes = "Introduction", []
    for ligne in texte.splitlines():
        entete = re.match(r"^#{2,3}\s+(.*)$", ligne)
        if entete:
            sections.append((titre, lignes))
            titre, lignes = entete.group(1).strip(), []
        else:
            lignes.append(ligne)
    sections.append((titre, lignes))
    return [(t, "\n".join(ls).strip()) for t, ls in sections]


def generer(racine: Path) -> list[dict]:
    unites: list[dict] = []
    for relatif, mode_defaut in SOURCES:
        chemin = racine / relatif
        if not chemin.exists():
            print(f"Source absente, écartée : {relatif}")
            continue
        texte = chemin.read_text(encoding="utf-8")
        for titre, corps in decouper(texte):
            if len(corps) < MINIMUM:
                continue
            if any(mot in titre.lower() for mot in SECTIONS_ECARTEES):
                continue
            unites.append(
                {
                    "id": f"U{len(unites) + 1:04d}",
                    "titre": titre,
                    "mode": mode_depuis_titre(titre, mode_defaut),
                    "source": chemin.name,
                    "texte": corps[:2400],
                }
            )
    return unites


def main() -> int:
    parseur = argparse.ArgumentParser(description="Génère data/connaissances.json")
    parseur.add_argument(
        "--racine",
        default=str(Path.home() / "workspace" / "syntropie-contacts"),
        help="Racine locale de Syntropie > IA",
    )
    parseur.add_argument(
        "--sortie",
        default=str(Path(__file__).resolve().parent.parent / "data" / "connaissances.json"),
        help="Fichier JSON de sortie",
    )
    args = parseur.parse_args()
    unites = generer(Path(args.racine))
    sortie = Path(args.sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(
        json.dumps(
            {
                "genere_depuis": "Syntropie > IA (fichiers vivants, copie locale)",
                "regle": "Répondre depuis le corpus, citer la pièce ; hors corpus, "
                "le sujet relève d'un échange avec Jackson.",
                "unites": unites,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    par_mode: dict[str, int] = {}
    for unite in unites:
        par_mode[unite["mode"]] = par_mode.get(unite["mode"], 0) + 1
    print(f"{len(unites)} unités écrites dans {sortie} — par mode : {par_mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
