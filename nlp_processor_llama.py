import json
import ollama
import re

INPUT_FILE = "techcrunch_data_raw_20.json"
OUTPUT_FILE = "techcrunch_data_structured_llama_20.json"

# Le Prompt Système défini dans votre rapport [cite: 170]
SYSTEM_PROMPT = """
Tu es un expert en extraction de données financières. Analyse le texte suivant.
Si et seulement si le texte mentionne une levée de fonds, extrais : 
- le nom de la startup (startup)
- le montant (amount)
- la devise (currency)
- les investisseurs (investors - liste)
- le type de levée (round_type - ex: Series A, Seed)

Formate ta réponse uniquement en JSON strict. 
Si ce n'est pas une levée de fonds, renvoie un JSON vide {}.
"""

def process_articles_with_ai():
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        raw_articles = json.load(f)

    structured_data = []

    print(f"Démarrage de l'analyse IA sur {len(raw_articles)} articles...")

    for article in raw_articles:
        print(f"Analyse de : {article['title']}...")
        
        try:
            # Appel à Ollama (Llama 3) en local [cite: 166]
            response = ollama.chat(model='llama3', messages=[
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {'role': 'user', 'content': article['content'][:4000]} # On limite la taille pour la vitesse
            ])
            
            ai_content = response['message']['content']
            
            # Nettoyage basique pour trouver le JSON dans la réponse du LLM
            # Parfois le LLM ajoute du texte autour du JSON
            json_match = re.search(r"\{.*\}", ai_content, re.DOTALL)
            
            if json_match:
                extracted_info = json.loads(json_match.group())
                
                # On ne garde que si une startup est détectée
                if extracted_info.get("startup"):
                    # On fusionne les métadonnées (titre, lien) avec l'extraction IA
                    enriched_article = {**article, **extracted_info}
                    # On retire le texte complet brut pour alléger le JSON final
                    del enriched_article['content'] 
                    structured_data.append(enriched_article)
            
        except Exception as e:
            print(f"Erreur sur l'article : {e}")

    # Sauvegarde des données structurées
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(structured_data, f, ensure_ascii=False, indent=4)

    print(f"Traitement terminé. {len(structured_data)} levées de fonds détectées.")

if __name__ == "__main__":
    process_articles_with_ai()