"""Pré-qualification de diagnostic — un ATLAS en conversation.

La séquence suit l'ingénierie des exigences (méthode S01) : une
question à la fois, chaque réponse reformulée en exigence, et au
terme une fiche de pré-diagnostic en Markdown, prête à transmettre à
la machine des offres et des devis (M05) du pipeline de Syntropie.
"""

from __future__ import annotations

from datetime import date

QUESTIONS: tuple[tuple[str, str], ...] = (
    ("organisation", "Quelle organisation portez-vous, et quelle est sa taille approximative ?"),
    ("systeme", "Quel système est concerné — site, plateforme, exposition, système d'IA, ensemble de logiciels ?"),
    ("besoin", "Quel besoin ce système doit-il satisfaire, formulé depuis ses usages réels ?"),
    ("parties_prenantes", "Quelles parties prenantes le système sert-il, et qui décide en son nom ?"),
    ("contraintes", "Quelles contraintes pèsent sur le projet — délais, budget, techniques, réglementaires ?"),
    ("echeance", "À quelle échéance le système doit-il être en service ou en conformité ?"),
)


class Prequalification:
    def __init__(self) -> None:
        self.reponses: dict[str, str] = {}
        self.etape = 0

    @property
    def terminee(self) -> bool:
        return self.etape >= len(QUESTIONS)

    def question_courante(self) -> str | None:
        if self.terminee:
            return None
        return QUESTIONS[self.etape][1]

    def recevoir(self, reponse: str) -> str:
        """Enregistre une réponse et rend la question suivante ou la clôture."""
        if self.terminee:
            return "La fiche de pré-diagnostic est complète."
        champ = QUESTIONS[self.etape][0]
        self.reponses[champ] = reponse.strip()
        self.etape += 1
        suivante = self.question_courante()
        if suivante is None:
            return (
                "Pré-diagnostic complet. La fiche ci-dessous part vers la "
                "machine des offres (M05) ; Jackson la lit et répond "
                "personnellement."
            )
        return suivante

    def fiche(self) -> str:
        lignes = [
            "# Fiche de pré-diagnostic — ATLAS en conversation",
            "",
            f"Date : {date.today().isoformat()}",
            "Origine : concierge épistémique (site Syntropie)",
            "Destination : M05 — offres et devis",
            "",
            "## Exigences recueillies (formulation S01)",
            "",
        ]
        for champ, question in QUESTIONS:
            valeur = self.reponses.get(champ, "— à compléter —")
            lignes.append(f"- **{champ}** : {valeur}  ")
            lignes.append(f"  _(question posée : {question})_")
        lignes += [
            "",
            "## Suite",
            "",
            "Lecture par Jackson, puis proposition ATLAS (diagnostic "
            "système d'une semaine, 1 800 € HT — estimation à valider) "
            "ou orientation vers la méthode adéquate de la banque.",
        ]
        return "\n".join(lignes) + "\n"
