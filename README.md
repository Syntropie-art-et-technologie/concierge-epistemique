# concierge-epistemique — le chatbot qui reçoit au nom du système Syntropie

*Un projet du laboratoire public de [Syntropie](https://syntropie.netlify.app), agence de production et d'ingénierie culturelle — Paris.*
*Contact : syntropie.art@gmail.com · GitHub : [Syntropie-art-et-technologie](https://github.com/Syntropie-art-et-technologie)*

---

## Ce que démontre ce projet

Le produit central de Syntropie est **la possibilité d'articulation avec son système** : un organisme de recherche-création où des concepts, une cartographie, dix machines, un réseau de relations et un programme de recherche travaillent ensemble. Cette articulation porte un nom d'œuvre, donné par Jackson le 20 décembre 2026 : la **sculpture cybernétique** — le système relationnel de Syntropie rendu accessible aux participants par un paiement. Le produit vendu est l'**expérience syntropique** : l'entrée dans le système relationnel lui-même, vécue de l'intérieur. Le concierge épistémique en est la porte d'accès et le premier niveau — l'**articulation par le dialogue**. Il reçoit les personnes qui veulent interagir avec la réalité épistémique de Syntropie, dialogue depuis les textes mêmes du système, cite ses sources, et conduit chaque visiteur vers le niveau d'articulation qui lui correspond. Un niveau d'**accès participant** prolonge l'expérience : un accès approfondi à la sculpture cybernétique, dont l'ouverture publique est en préparation.

| Niveau | Forme | Ce qu'il ouvre du système |
|---|---|---|
| 1 | Articulation par le dialogue — ce concierge | Les concepts et la réalité épistémique |
| 2 | Articulation par le diagnostic — ATLAS (1 800 € HT, prix indicatif) | La cartographie et les méthodes, appliquées à votre système |
| 3 | Articulation par le projet — FLUX et les méthodes | Les machines et le réseau de relations, en construction commune |
| 4 | Articulation continue — CONTROL et les abonnements (1 200 € HT/mois, prix indicatif) | Une relation durable et supervisée entre les deux systèmes |

Chaque articulation fait l'objet d'une proposition écrite adaptée au système du partenaire : syntropie.art@gmail.com.

## Les quatre modes d'interaction

1. **Dialogue conceptuel** — syntropie, résonance, conscience hybride, énergie morphique, futurabilité, transversalité : les concepts expliqués dans les termes de Jackson, sources citées.
2. **Exploration des méthodes et offres** — les banques (automatisation, données × systèmes, ingénierie de systèmes) et les offres packagées, prix indicatifs.
3. **Pré-qualification de diagnostic** — un ATLAS en conversation : six questions d'ingénierie des exigences (méthode S01), et au terme une fiche de pré-diagnostic transmise à la machine des offres (M05).
4. **Articulation et partenariats** — le mode central de conversion : qualifier la forme d'articulation cherchée (dialogue, diagnostic, projet, continu) et conduire la personne vers son niveau.

## La règle de fidélité

Le concierge répond **depuis le corpus** et cite la pièce de chaque affirmation. Hors corpus, il le dit — « cela relève d'un échange avec Jackson » — et dirige vers syntropie.art@gmail.com. L'abstention est renforcée depuis le 20 décembre 2026 : répondre exige un score de pertinence suffisant, une couverture d'au moins la moitié des mots de contenu de la question par les pièces retrouvées, et un ancrage dans le système Syntropie — une question d'information pratique sur un lieu tiers (horaires du musée du Louvre, tarifs d'entrée des musées nationaux) reçoit l'abstention, jamais un passage hors sujet. La batterie de tests couvre ces cas proches du vocabulaire culturel. Il formule affirmativement, propose uniquement ce que Syntropie peut réaliser avec sa capacité réelle, et ne démarche personne : il reçoit.

## Architecture

```
concierge-epistemique/
├── concierge/            moteur Python (bibliothèque standard uniquement)
│   ├── corpus.py         charge le pack JSON, index TF-IDF
│   ├── moteur.py         routage des modes, réponses extractives citées,
│   │                     abstention renforcée hors corpus (score,
│   │                     couverture lexicale, ancrage au système)
│   ├── prompts.py        prompts système des quatre modes (règles incluses)
│   ├── gemini.py         adaptateur API Gemini — clé lue dans
│   │                     l'environnement (GEMINI_API_KEY), jamais dans le code
│   ├── prequalification.py  séquence S01 et fiche de pré-diagnostic (M05)
│   └── journal.py        journalisation JSONL gouvernée par le consentement
├── scripts/
│   └── generer_corpus.py génère data/connaissances.json depuis les
│                         fichiers vivants du système documentaire Syntropie
├── data/connaissances.json  pack généré : 221 unités citables
│                         (55 conceptuel, 118 offres, 48 partenariats)
├── widget/               widget web statique (recherche côté client,
│                         génération via la fonction, repli extractif local)
├── netlify/functions/
│   └── concierge.mjs     fonction serverless proxy vers l'API Gemini
├── cli.py                interface en ligne de commande
└── tests/                14 tests, bibliothèque standard, hors ligne
```

Le pack de connaissances est généré depuis sept fichiers vivants du système documentaire de Syntropie (concepts clés, résumé philosophique, fusions ingénierie de systèmes et données × systèmes, banque automatisation, programme de recherche-création, système de rémunération) ; les sections de tenue interne (journaux des étapes) en sont écartées. Régénérer le pack après chaque fusion documentaire :

```bash
python3 scripts/generer_corpus.py
```

## Usage

```bash
python3 cli.py ask "Qu'est-ce que l'énergie morphique ?"
python3 cli.py ask "Que propose l'offre ATLAS ?" --mode offres
python3 cli.py prequalifier                 # séquence guidée, fiche M05
python3 cli.py ask "..." --gemini           # enrichit via l'API si la clé est présente
python3 -m unittest discover -s tests       # 12 tests, tous hors ligne
```

Sans clé API, le moteur déterministe répond depuis le corpus : le prototype fonctionne et se teste entièrement hors ligne. Avec `GEMINI_API_KEY` dans l'environnement, l'adaptateur enrichit les réponses (modèle léger par défaut, `gemini-2.5-flash`, préfixe stable lu en cache — protocole d'optimisation de l'énergie de Syntropie). Le test de l'adaptateur est moqué : aucun appel réseau dans la suite de tests.

## Intégration au site

Le widget est intégré à la source du site v2 (`site-syntropie-v2/`, dossier 06 de Syntropie > IA) : section en page d'accueil, page autonome `/concierge/`, pack servi en statique, fonction serverless dans `netlify/functions/` et `netlify.toml` déclarant le dossier des fonctions. Le moteur déterministe côté client répond dès le déploiement statique ; l'inférence Gemini s'active quand la variable `GEMINI_API_KEY` est déclarée dans l'environnement Netlify. La mise en ligne publique attend la validation de Jackson.

## Articulation avec le laboratoire

- [syntropie-knowledge-agent-web3](https://github.com/Syntropie-art-et-technologie/syntropie-knowledge-agent-web3) — le moteur documentaire extractif dont le concierge hérite la discipline de citation.
- [ai-evaluation-lab](https://github.com/Syntropie-art-et-technologie/ai-evaluation-lab) — les campagnes d'évaluation qui mesureront la qualité du concierge (fidélité au corpus, citations, abstentions correctes).
- [agent-control-room](https://github.com/Syntropie-art-et-technologie/agent-control-room) — la supervision : permissions, budgets, validations humaines des opérations du bot en production.
- [syntropie-mcp-registre](https://github.com/Syntropie-art-et-technologie/syntropie-mcp-registre) — le registre interrogeable, source future d'unités vivantes pour le corpus.
- [syntropie-triage-courriels](https://github.com/Syntropie-art-et-technologie/syntropie-triage-courriels) — la qualification des courriels entrants, sœur de la pré-qualification du concierge.

## Données et consentement

Avec consentement affiché et coché, l'échange est journalisé vers la mémoire de l'organisme (M10) ; sans consentement, seul un compteur anonyme subsiste — aucune donnée personnelle, aucune question, aucune réponse. Les conversations ne déclenchent aucun démarchage : les écrans du système relationnel (déjà-contactés, ne-plus-contacter, contacts proches en voie personnelle) gouvernent toute relance issue d'une conversation.

## Licence

MIT — voir `LICENSE`.
