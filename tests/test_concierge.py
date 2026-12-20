"""Tests du concierge épistémique — bibliothèque standard, hors ligne."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from concierge import Concierge, Corpus, Prequalification  # noqa: E402
from concierge.gemini import construire_charge, reponse_gemini  # noqa: E402
from concierge.journal import enregistrer  # noqa: E402
from concierge.moteur import detecter_mode  # noqa: E402


def corpus_depuis_pack() -> Corpus:
    return Corpus.depuis_json(RACINE / "data" / "connaissances.json")


class TestCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = corpus_depuis_pack()

    def test_pack_present_et_quatre_modes(self) -> None:
        modes = {u.mode for u in self.corpus.unites}
        self.assertGreaterEqual(len(self.corpus.unites), 40)
        for mode in ("conceptuel", "offres", "partenariats"):
            self.assertIn(mode, modes)

    def test_recherche_cite_les_pieces(self) -> None:
        resultats = self.corpus.rechercher("énergie morphique réseau relations")
        self.assertTrue(resultats)
        unite, _ = resultats[0]
        self.assertIn("morphique", unite.texte.lower() + unite.titre.lower())


class TestMoteur(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.concierge = Concierge(corpus_depuis_pack())

    def test_routage_des_modes(self) -> None:
        self.assertEqual(detecter_mode("Qu'est-ce que la résonance ?"), "conceptuel")
        self.assertEqual(detecter_mode("Combien coûte la supervision ?"), "offres")
        self.assertEqual(
            detecter_mode("Je cherche un partenariat de consortium"), "partenariats"
        )

    def test_reponse_avec_citations(self) -> None:
        resultat = self.concierge.repondre("Qu'est-ce que l'énergie morphique ?")
        self.assertFalse(resultat["hors_corpus"])
        self.assertTrue(resultat["citations"])
        self.assertIn("Sources :", resultat["reponse"])

    def test_hors_corpus_releve_de_jackson(self) -> None:
        resultat = self.concierge.repondre(
            "Quelle est la recette de la tarte aux quetsches de ma grand-mère ?"
        )
        self.assertTrue(resultat["hors_corpus"])
        self.assertIn("échange avec Jackson", resultat["reponse"])

    def test_prix_presentes_en_estimations(self) -> None:
        resultat = self.concierge.repondre("Que propose l'offre ATLAS ?", mode="offres")
        self.assertIn("estimation", resultat["reponse"].lower())


class TestAbstentionRenforcee(unittest.TestCase):
    """Questions hors corpus proches du vocabulaire culturel : le
    concierge s'abstient au lieu de répondre avec des passages hors
    sujet. Questions du corpus : il répond, citations à l'appui."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.concierge = Concierge(corpus_depuis_pack())

    def test_questions_culturelles_hors_corpus(self) -> None:
        questions = [
            "Quels sont les horaires du musée du Louvre ?",
            "Le musée d'Orsay est-il ouvert le mardi ?",
            "Quels sont les tarifs d'entrée des musées nationaux ?",
            "Quelles expositions voir à Paris ce week-end ?",
            "Comment réserver une visite guidée au musée ?",
            "Combien coûte un billet pour le Centre Pompidou ?",
            "Où manger près du musée Picasso ?",
            "Qui a peint la Joconde ?",
            "Quelle est la météo à Paris demain ?",
        ]
        for question in questions:
            with self.subTest(question=question):
                resultat = self.concierge.repondre(question)
                self.assertTrue(resultat["hors_corpus"], question)
                self.assertEqual(resultat["citations"], [])

    def test_questions_du_corpus_repondues(self) -> None:
        questions = [
            "Qu'est-ce que l'énergie morphique ?",
            "Qu'est-ce que la résonance ?",
            "Que propose l'offre ATLAS ?",
            "Combien coûte la supervision ?",
            "Quelles sont vos méthodes d'automatisation ?",
            "Je cherche un partenariat de consortium",
            "Comment fonctionne la pré-qualification ?",
        ]
        for question in questions:
            with self.subTest(question=question):
                resultat = self.concierge.repondre(question)
                self.assertFalse(resultat["hors_corpus"], question)
                self.assertTrue(resultat["citations"])


class TestPrequalification(unittest.TestCase):
    def test_sequence_complete_produit_la_fiche(self) -> None:
        seq = Prequalification()
        reponses = [
            "Un musée municipal, 40 personnes",
            "Une plateforme d'archives et un site",
            "Rendre les collections interrogeables par les publics",
            "Conservateurs, publics, direction du musée",
            "Budget contraint, échéance réglementaire en 2027",
            "Mise en service à l'automne 2027",
        ]
        for reponse in reponses:
            seq.recevoir(reponse)
        self.assertTrue(seq.terminee)
        fiche = seq.fiche()
        self.assertIn("M05", fiche)
        self.assertIn("musée municipal", fiche)
        self.assertIn("ATLAS", fiche)


class TestJournal(unittest.TestCase):
    def test_sans_consentement_aucun_contenu(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "journal.jsonl"
            enregistrer(chemin, "question privée", "réponse", "conceptuel", False)
            ligne = json.loads(chemin.read_text(encoding="utf-8").strip())
            self.assertEqual(ligne["type"], "compteur")
            self.assertNotIn("question", ligne)

    def test_avec_consentement_echange_conserve(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "journal.jsonl"
            enregistrer(chemin, "question", "réponse", "offres", True)
            ligne = json.loads(chemin.read_text(encoding="utf-8").strip())
            self.assertEqual(ligne["type"], "echange")
            self.assertEqual(ligne["question"], "question")


class _FausseReponse:
    def __init__(self, charge: dict) -> None:
        self._charge = charge

    def read(self) -> bytes:
        return json.dumps(self._charge).encode("utf-8")

    def __enter__(self) -> "_FausseReponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestGemini(unittest.TestCase):
    def test_sans_cle_aucun_appel(self) -> None:
        self.assertIsNone(
            reponse_gemini("question", "conceptuel", ["passage"], cle="")
        )

    def test_charge_porte_le_prompt_du_mode(self) -> None:
        charge = construire_charge("question", "offres", ["un passage"])
        self.assertIn("estimations", json.dumps(charge, ensure_ascii=False))

    def test_avec_cle_moquee_reponse_lue(self) -> None:
        def faux_ouvreur(requete, timeout=0):  # noqa: ANN001, ANN202
            entetes = {k.lower() for k in requete.headers}
            self.assertIn("x-goog-api-key", entetes)
            return _FausseReponse(
                {"candidates": [{"content": {"parts": [{"text": "Réponse enrichie."}]}}]}
            )

        texte = reponse_gemini(
            "question", "conceptuel", ["passage"], cle="cle-de-test", ouvreur=faux_ouvreur
        )
        self.assertEqual(texte, "Réponse enrichie.")


if __name__ == "__main__":
    unittest.main()
