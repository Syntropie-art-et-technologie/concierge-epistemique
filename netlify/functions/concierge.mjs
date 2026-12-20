// Fonction serverless du concierge épistémique (proxy Gemini).
//
// Déploiement : placer ce fichier dans netlify/functions/ du site et
// déclarer la variable d'environnement GEMINI_API_KEY dans Netlify.
// La clé vit uniquement dans l'environnement du fournisseur — jamais
// dans le code, jamais dans un fichier du dépôt ni du site statique.
//
// Entrée JSON : { question, mode, passages[], citations[], consentement }
// Sortie JSON : { reponse }
// Sans clé configurée, la fonction rend 503 et le widget bascule sur
// sa réponse extractive locale (mode dégradé déterministe).

const PROMPTS = {
  conceptuel:
    "Tu es le concierge épistémique de Syntropie. Mode : dialogue conceptuel. " +
    "Tu réponds uniquement depuis les passages fournis, tu cites la pièce de " +
    "chaque affirmation, tu formules affirmativement et tu présentes les " +
    "concepts dans les termes de Jackson Cardoso Leite.",
  offres:
    "Tu es le concierge épistémique de Syntropie. Mode : méthodes et offres. " +
    "Tu réponds uniquement depuis les passages fournis, tu cites la pièce de " +
    "chaque affirmation, et tu présentes tout prix comme une estimation à " +
    "valider par Jackson.",
  prequalification:
    "Tu es le concierge épistémique de Syntropie. Mode : pré-qualification " +
    "de diagnostic (ATLAS en conversation, ingénierie des exigences S01). " +
    "Tu poses une question à la fois et tu reformules chaque réponse en exigence.",
  partenariats:
    "Tu es le concierge épistémique de Syntropie. Mode : partenariats et " +
    "recherche. Tu réponds uniquement depuis les passages fournis, tu cites " +
    "la pièce de chaque affirmation, et tu promets uniquement ce que les " +
    "fichiers établissent.",
};

const MODELE = "gemini-2.5-flash"; // modèle léger par défaut (protocole énergie)

export default async (req) => {
  if (req.method !== "POST") {
    return new Response("Méthode non autorisée", { status: 405 });
  }
  const cle = process.env.GEMINI_API_KEY;
  if (!cle) {
    return Response.json(
      { erreur: "Inférence non configurée : le widget répond en mode dégradé." },
      { status: 503 }
    );
  }
  let corps;
  try {
    corps = await req.json();
  } catch {
    return Response.json({ erreur: "Corps JSON illisible." }, { status: 400 });
  }
  const { question, mode, passages = [], citations = [] } = corps;
  if (!question || !PROMPTS[mode]) {
    return Response.json({ erreur: "Question ou mode manquant." }, { status: 400 });
  }
  const contexte = passages
    .map((p, i) => `[Passage ${i + 1}] ${p}`)
    .join("\n\n");
  const charge = {
    system_instruction: { parts: [{ text: PROMPTS[mode] }] },
    contents: [
      {
        role: "user",
        parts: [
          { text: `Passages du corpus :\n${contexte}\n\nQuestion : ${question}` },
        ],
      },
    ],
    generationConfig: { temperature: 0.3, maxOutputTokens: 900 },
  };
  const reponseApi = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/${MODELE}:generateContent`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-goog-api-key": cle },
      body: JSON.stringify(charge),
    }
  );
  if (!reponseApi.ok) {
    return Response.json(
      { erreur: "L'inférence a échoué : le widget répond en mode dégradé." },
      { status: 502 }
    );
  }
  const donnees = await reponseApi.json();
  const texte = (donnees.candidates?.[0]?.content?.parts ?? [])
    .map((p) => p.text ?? "")
    .join("")
    .trim();
  if (!texte) {
    return Response.json(
      { erreur: "Réponse vide : le widget répond en mode dégradé." },
      { status: 502 }
    );
  }
  const pied = citations.length
    ? `\n\nSources : ${citations.join(" ; ")}.`
    : "";
  return Response.json({ reponse: texte + pied });
};
