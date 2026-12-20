/* Concierge épistémique de Syntropie — widget statique.
   Récupère le pack de connaissances (connaissances.json, servi en
   statique), fait la recherche côté navigateur, puis demande la
   génération à la fonction serverless (/.netlify/functions/concierge).
   Sans fonction joignable, le widget compose la réponse extractive
   depuis les passages — le même mode dégradé que le moteur Python. */
(function () {
  "use strict";

  var SEUIL = 0.08;
  var unites = [];
  var indexInverse = {};
  var normes = [];

  function normaliser(texte) {
    return texte.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  }

  function jetons(texte) {
    return normaliser(texte).match(/[a-z0-9]+/g) || [];
  }

  function construireIndex() {
    var df = {};
    var frequences = unites.map(function (u) {
      var compte = {};
      jetons(u.titre + " " + u.texte).forEach(function (m) {
        compte[m] = (compte[m] || 0) + 1;
      });
      Object.keys(compte).forEach(function (m) { df[m] = (df[m] || 0) + 1; });
      return compte;
    });
    unites.forEach(function (u, i) {
      var vecteur = {};
      var norme = 0;
      Object.keys(frequences[i]).forEach(function (m) {
        var idf = Math.log((unites.length + 1) / (df[m] + 1)) + 1;
        var poids = frequences[i][m] * idf;
        vecteur[m] = poids;
        norme += poids * poids;
      });
      indexInverse[i] = vecteur;
      normes[i] = Math.sqrt(norme) || 1;
    });
    construireIndex.df = df;
  }

  function rechercher(question, mode) {
    var mots = Array.from(new Set(jetons(question)));
    if (!mots.length) return [];
    var df = construireIndex.df || {};
    var qvec = {};
    var qnorme = 0;
    mots.forEach(function (m) {
      var idf = Math.log((unites.length + 1) / ((df[m] || 0) + 1)) + 1;
      qvec[m] = idf;
      qnorme += idf * idf;
    });
    qnorme = Math.sqrt(qnorme) || 1;
    var resultats = [];
    unites.forEach(function (u, i) {
      if (mode && mode !== "auto" && u.mode !== mode) return;
      var produit = 0;
      mots.forEach(function (m) { produit += (qvec[m] || 0) * (indexInverse[i][m] || 0); });
      var score = produit / (qnorme * normes[i]);
      if (score > 0) resultats.push({ unite: u, score: score });
    });
    resultats.sort(function (a, b) { return b.score - a.score; });
    return resultats.slice(0, 3);
  }

  function reponseExtractive(resultats) {
    var lignes = resultats.map(function (r) {
      var phrases = r.unite.texte.replace(/\s+/g, " ").split(/(?<=[.!?])\s+/)
        .map(function (p) { return p.replace(/[*_`#>]/g, "").trim(); })
        .filter(function (p) { return p.length >= 40 && p.length <= 420; })
        .slice(0, 3);
      return phrases.map(function (p) { return "— " + p; }).join("\n");
    });
    var sources = resultats.map(function (r) {
      return r.unite.source + " — " + r.unite.titre;
    });
    return lignes.join("\n") + "\n\nSources : " + sources.join(" ; ") + ".";
  }

  function afficher(texte, classe) {
    var zone = document.getElementById("concierge-reponse");
    zone.textContent = texte;
    zone.className = classe || "";
  }

  function demander() {
    var question = document.getElementById("concierge-question").value.trim();
    var mode = document.getElementById("concierge-mode").value;
    var consentement = document.getElementById("concierge-consentement").checked;
    if (!question) return;
    var resultats = rechercher(question, mode);
    if (!resultats.length || resultats[0].score < SEUIL) {
      afficher("Ce sujet dépasse le corpus que je porte : il relève d'un échange " +
        "avec Jackson. Écrivez à syntropie.art@gmail.com — chaque message reçu " +
        "entre dans le système relationnel de Syntropie et reçoit une réponse humaine.");
      return;
    }
    afficher("Réflexion en cours…");
    fetch("/.netlify/functions/concierge", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: question,
        mode: resultats[0].unite.mode,
        passages: resultats.map(function (r) { return r.unite.texte; }),
        citations: resultats.map(function (r) {
          return r.unite.source + " — " + r.unite.titre;
        }),
        consentement: consentement
      })
    }).then(function (reponse) {
      if (!reponse.ok) throw new Error("fonction injoignable");
      return reponse.json();
    }).then(function (donnees) {
      afficher(donnees.reponse);
    }).catch(function () {
      afficher(reponseExtractive(resultats));
    });
  }

  function chargerCorpus() {
    // Page autonome du widget : connaissances.json au même niveau.
    // Widget intégré à la page d'accueil du site : dossier concierge/.
    return fetch("concierge/connaissances.json")
      .then(function (r) {
        if (!r.ok) throw new Error("chemin intégré indisponible");
        return r.json();
      })
      .catch(function () {
        return fetch("connaissances.json").then(function (r) { return r.json(); });
      });
  }

  document.addEventListener("DOMContentLoaded", function () {
    chargerCorpus()
      .then(function (donnees) {
        unites = donnees.unites;
        construireIndex();
        document.getElementById("concierge-envoi").disabled = false;
      })
      .catch(function () {
        afficher("Le corpus du concierge se charge depuis le pack de connaissances ; " +
          "rechargez la page, ou écrivez à syntropie.art@gmail.com.");
      });
    document.getElementById("concierge-envoi").addEventListener("click", demander);
  });
})();
