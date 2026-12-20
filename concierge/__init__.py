"""Concierge épistémique de Syntropie — organe de réception dialogique.

Le moteur déterministe répond depuis un corpus de connaissances généré
à partir des fichiers vivants de Syntropie > IA, avec citations des
pièces. L'adaptateur Gemini enrichit les réponses quand une clé API est
présente dans l'environnement ; le prototype fonctionne et se teste
entièrement hors ligne.
"""

from .corpus import Corpus, Unite
from .moteur import Concierge, MODES
from .prequalification import Prequalification

__all__ = ["Corpus", "Unite", "Concierge", "MODES", "Prequalification"]
