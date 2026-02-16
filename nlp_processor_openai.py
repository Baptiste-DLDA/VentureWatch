import json
import os
from openai import OpenAI
from dotenv import load_dotenv

# Charge les variables d'environnement depuis le fichier .env
load_dotenv()

# Configuration
INPUT_FILE = "techcrunch_data_raw_20.json"
OUTPUT_FILE = "techcrunch_data_structured_openai_20.json"
# Modèle suggéré : gpt-4o-mini (rapide et peu coûteux) ou gpt-4o (plus précis)
OPENAI_MODEL = "gpt-4o-mini" 

# Initialisation du client OpenAI
# La clé est récupérée automatiquement via os.environ si elle est chargée
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("Clé API introuvable. Vérifiez votre fichier .env")

client = OpenAI(api_key=api_key)

SYSTEM_PROMPT = """
Tu es un expert en extraction de données financières. Analyse le texte suivant.
Si et seulement si le texte mentionne une levée de fonds, extrais : 
- le nom de la startup (startup)
- le montant (amount)
- la devise (currency)
- les investisseurs (investors - liste de strings)
- le type de levée (round_type - ex: Series A, Seed)

Formate ta réponse uniquement en JSON strict.
Si ce n'est pas une levée de fonds, renvoie un JSON vide {}.
"""

def process_articles_with_openai():
    # Vérification de l'existence du fichier d'entrée
    if not os.path.exists(INPUT_FILE):
        print(f"Erreur : Le fichier {INPUT_FILE} n'existe pas.")
        return

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        raw_articles = json.load(f)

    structured_data = []

    print(f"Démarrage de l'analyse OpenAI ({OPENAI_MODEL}) sur {len(raw_articles)} articles...")

    for i, article in enumerate(raw_articles):
        title = article.get('title', 'Sans titre')
        print(f"[{i+1}/{len(raw_articles)}] Analyse de : {title}...")
        
        try:
            response = client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    # On augmente la limite de caractères car OpenAI gère de plus grands contextes
                    {"role": "user", "content": article.get('content', '')[:12000]} 
                ],
                # Force le modèle à renvoyer un JSON valide (très important)
                response_format={"type": "json_object"},
                temperature=0  # Réduit l'aléatoire pour une extraction plus factuelle
            )

            ai_content = response.choices[0].message.content
            
            # Parsing direct du JSON (plus fiable grâce au JSON mode)
            extracted_info = json.loads(ai_content)
            
            # On ne garde que si une startup est détectée et que le JSON n'est pas vide
            if extracted_info.get("startup"):
                # On fusionne les métadonnées (titre, lien) avec l'extraction IA
                enriched_article = {**article, **extracted_info}
                
                # On retire le texte complet brut pour alléger le JSON final
                if 'content' in enriched_article:
                    del enriched_article['content']
                
                structured_data.append(enriched_article)
                print(f"   -> Levée détectée : {extracted_info['startup']}")
            else:
                print("   -> Aucune levée détectée.")

        except json.JSONDecodeError:
            print("   -> Erreur : La réponse de l'IA n'était pas un JSON valide.")
        except Exception as e:
            print(f"   -> Erreur technique sur l'article : {e}")

    # Sauvegarde des données structurées
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(structured_data, f, ensure_ascii=False, indent=4)

    print(f"\nTraitement terminé. {len(structured_data)} levées de fonds sauvegardées dans {OUTPUT_FILE}.")

if __name__ == "__main__":
    process_articles_with_openai()