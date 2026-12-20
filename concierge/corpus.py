"""Corpus de connaissances du concierge épistémique.

Les unités sont générées par `scripts/generer_corpus.py` depuis les
fichiers vivants de Syntropie > IA et conservées en JSON : chaque
unité porte son identifiant, son titre, son mode, sa pièce source et
son texte. La recherche est un TF-IDF en bibliothèque standard,
insensible à la casse et aux accents, dans la lignée du laboratoire.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


def normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return texte


def jetons(texte: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", normaliser(texte))


@dataclass
class Unite:
    id: str
    titre: str
    mode: str
    source: str
    texte: str

    def citation(self) -> str:
        return f"{self.source} — {self.titre}"


class Corpus:
    def __init__(self, unites: list[Unite]):
        self.unites = unites
        self._index: dict[str, dict[int, float]] = {}
        self._normes: list[float] = []
        self._construire()

    @classmethod
    def depuis_json(cls, chemin: str | Path) -> "Corpus":
        donnees = json.loads(Path(chemin).read_text(encoding="utf-8"))
        return cls([Unite(**u) for u in donnees["unites"]])

    def _construire(self) -> None:
        n = len(self.unites)
        frequences: list[dict[str, int]] = []
        df: dict[str, int] = {}
        for unite in self.unites:
            compte: dict[str, int] = {}
            for mot in jetons(unite.titre + " " + unite.texte):
                compte[mot] = compte.get(mot, 0) + 1
            frequences.append(compte)
            for mot in compte:
                df[mot] = df.get(mot, 0) + 1
        for i, compte in enumerate(frequences):
            vecteur: dict[int, float] = {}
            norme = 0.0
            for mot, tf in compte.items():
                idf = math.log((n + 1) / (df[mot] + 1)) + 1.0
                poids = tf * idf
                vecteur[hash(mot) % (2**31)] = poids
                norme += poids * poids
            self._index[i] = vecteur  # type: ignore[assignment]
            self._normes.append(math.sqrt(norme) or 1.0)
        self._df = df
        self._n = n
        self._frequences = frequences

    def jetons_de(self, unite: Unite) -> set[str]:
        """Ensemble des jetons d'une unité (titre + texte)."""
        return set(self._frequences[self.unites.index(unite)].keys())

    def rechercher(
        self, question: str, mode: str | None = None, top_k: int = 3
    ) -> list[tuple[Unite, float]]:
        mots = jetons(question)
        if not mots:
            return []
        qvec: dict[int, float] = {}
        for mot in set(mots):
            idf = math.log((self._n + 1) / (self._df.get(mot, 0) + 1)) + 1.0
            qvec[hash(mot) % (2**31)] = idf
        qnorme = math.sqrt(sum(v * v for v in qvec.values())) or 1.0
        resultats: list[tuple[Unite, float]] = []
        for i, unite in enumerate(self.unites):
            if mode is not None and unite.mode != mode:
                continue
            vecteur = self._index[i]
            produit = sum(qvec.get(k, 0.0) * v for k, v in vecteur.items())
            score = produit / (qnorme * self._normes[i])
            if score > 0:
                resultats.append((unite, score))
        resultats.sort(key=lambda r: r[1], reverse=True)
        return resultats[:top_k]
