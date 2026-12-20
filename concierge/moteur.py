"""Moteur de dialogue en mode dégradé déterministe.

Sans aucun appel externe, le moteur route la question vers un mode,
retrouve les passages du corpus, compose une réponse extractive à
partir des phrases mêmes des pièces et cite chaque passage. Sous le
seuil de pertinence, il applique la règle de fidélité : le sujet
relève d'un échange avec Jackson.

L'abstention repose sur trois conditions cumulatives pour répondre :
un score TF-IDF au-dessus du seuil, une couverture lexicale d'au
moins la moitié des mots de contenu de la question par les pièces
retrouvées, et l'absence d'une intention de visite d'institution
tierce (horaires, billets, visites guidées…) dépourvue d'ancre dans
le système Syntropie. Une question proche du vocabulaire culturel
général — les horaires du musée du Louvre, les tarifs d'entrée des
musées nationaux — s'abstient ainsi au lieu de répondre à côté.
"""

from __future__ import annotations

import re

from .corpus import Corpus, jetons

MODES = ("conceptuel", "offres", "prequalification", "partenariats")

SEUIL = 0.08

COUVERTURE_MINIMALE = 0.5

MOTS_VIDES = frozenset(
    "quel quelle quels quelles comment combien pourquoi quand quoi "
    "sont etes etre avoir vais allez allons avec chez dans pour plus "
    "tres peu vous votre vos notre nos mes tes ses leurs cette ces "
    "celui celle ceci cela comme dont alors aussi apres avant entre "
    "contre".split()
)

# Intentions de visite d'une institution tierce : le corpus porte
# Syntropie, jamais l'information pratique des autres lieux.
INTENTIONS_VISITE = frozenset(
    "horaires horaire billet billets billetterie visite visites "
    "guidee guidees ouvert ouverte ouverture expositions".split()
)

# Ancres du système : leur présence rattache la question au corpus.
ANCRES = frozenset(
    "syntropie atlas flux control diagnostic devis prestation "
    "prestations automatisation methode methodes offre offres "
    "partenariat partenariats consortium supervision resonance "
    "morphique cybernetique transversalite transculturalite "
    "futurabilite prequalification qualification brendon pepite "
    "objetos univers concierge jackson laboratoire systeme".split()
)


def jetons_contenu(question: str) -> set[str]:
    """Mots de contenu de la question (longueur ≥ 3, hors mots vides)."""
    return {t for t in jetons(question)
            if len(t) >= 3 and t not in MOTS_VIDES}


def intention_visite_sans_ancre(contenu: set[str]) -> bool:
    """Vrai pour une question d'information pratique sur un lieu
    tiers, sans aucun rattachement au système Syntropie."""
    if contenu & ANCRES:
        return False
    if contenu & INTENTIONS_VISITE:
        return True
    return "tarifs" in contenu and "entree" in contenu

_SIGNAUX: dict[str, tuple[str, ...]] = {
    "prequalification": (
        "diagnostic", "pré-diagnostic", "prediagnostic", "atlas",
        "qualifier", "qualification", "notre système", "notre besoin",
    ),
    "offres": (
        "offre", "prix", "tarif", "coût", "combien", "méthode",
        "automatisation", "flux", "control", "supervision",
        "gouvernance", "exigences", "interopérabilité", "résilience",
        "prestation", "mission", "devis",
    ),
    "partenariats": (
        "partenariat", "partenaire", "coopération", "consortium",
        "sous-traitance", "recherche-création", "paris 8",
        "programme 2027", "brendon", "pépite", "collaboration",
    ),
    "conceptuel": (
        "syntropie", "résonance", "conscience hybride",
        "énergie morphique", "futurabilité", "transversalité",
        "transculturalité", "cybernétique", "concept", "philosophie",
        "qu'est-ce que", "que signifie", "définir",
    ),
}

_INTRODUCTIONS = {
    "conceptuel": "Depuis le corpus conceptuel de Syntropie :",
    "offres": "Depuis les banques de méthodes et les offres de Syntropie "
    "(prix en estimations, à valider par Jackson) :",
    "partenariats": "Depuis les articulations documentées de Syntropie :",
    "prequalification": "Le mode pré-qualification conduit un ATLAS en "
    "conversation ; le moteur déterministe en présente ici les passages "
    "de référence :",
}

HORS_CORPUS = (
    "Ce sujet dépasse le corpus que je porte : il relève d'un échange "
    "avec Jackson. Écrivez à syntropie.art@gmail.com — chaque message "
    "reçu entre dans le système relationnel de Syntropie et reçoit une "
    "réponse humaine."
)


def detecter_mode(question: str) -> str:
    texte = " " + question.lower() + " "
    meilleur, score_max = "conceptuel", 0
    for mode, signaux in _SIGNAUX.items():
        score = sum(1 for s in signaux if s in texte)
        if score > score_max:
            meilleur, score_max = mode, score
    return meilleur


def _phrases(texte: str, maximum: int = 3) -> list[str]:
    morceaux = re.split(r"(?<=[.!?])\s+", texte.replace("\n", " "))
    propres = []
    for morceau in morceaux:
        morceau = re.sub(r"[*_`#>]", "", morceau).strip()
        if 40 <= len(morceau) <= 420:
            propres.append(morceau)
        if len(propres) >= maximum:
            break
    return propres


class Concierge:
    def __init__(self, corpus: Corpus):
        self.corpus = corpus

    def _pertinent(self, question: str, resultats: list) -> bool:
        """Trois conditions cumulatives : score, couverture, ancrage."""
        if not resultats or resultats[0][1] < SEUIL:
            return False
        contenu = jetons_contenu(question)
        if not contenu:
            return False
        if intention_visite_sans_ancre(contenu):
            return False
        couverts: set[str] = set()
        for unite, _score in resultats:
            couverts |= self.corpus.jetons_de(unite)
        return len(contenu & couverts) / len(contenu) >= COUVERTURE_MINIMALE

    def repondre(self, question: str, mode: str = "auto") -> dict:
        mode_retenu = detecter_mode(question) if mode == "auto" else mode
        resultats = self.corpus.rechercher(question, mode=mode_retenu)
        if not self._pertinent(question, resultats):
            # Repli transversal : un autre mode porte peut-être la pièce.
            resultats = self.corpus.rechercher(question)
            if not self._pertinent(question, resultats):
                return {
                    "mode": mode_retenu,
                    "reponse": HORS_CORPUS,
                    "citations": [],
                    "hors_corpus": True,
                }
            mode_retenu = resultats[0][0].mode
        lignes = [_INTRODUCTIONS[mode_retenu], ""]
        citations = []
        for unite, _score in resultats:
            for phrase in _phrases(unite.texte):
                lignes.append(f"— {phrase}")
            citations.append(unite.citation())
        lignes.append("")
        lignes.append("Sources : " + " ; ".join(citations) + ".")
        return {
            "mode": mode_retenu,
            "reponse": "\n".join(lignes),
            "citations": citations,
            "hors_corpus": False,
        }
