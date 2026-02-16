import json
import re
import spacy
from spacy.matcher import Matcher

# Configuration
INPUT_FILE = "techcrunch_data_raw_20.json"
OUTPUT_FILE = "techcrunch_data_structured_spacy_20.json"

# Chargement du modèle NLP anglais
print("Chargement du modèle spaCy...")
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Erreur : Modèle spaCy introuvable. Lancez : python -m spacy download en_core_web_sm")
    exit()

def extract_money(text):
    """
    Extrait le montant via Regex.
    Cherche des patterns comme '$10 million', '$5M', '€2.5B'.
    """
    # Regex pour capturer Symbole + Montant + Multiplicateur (M/B/million)
    pattern = r'(\$|€|£|USD|EUR)\s?(\d+(?:\.\d+)?)\s?(million|billion|m|b|k)?'
    match = re.search(pattern, text, re.IGNORECASE)
    
    if match:
        currency = match.group(1)
        amount = match.group(2)
        multiplier = match.group(3)
        
        # Reconstruction propre
        full_amount = f"{amount} {multiplier if multiplier else ''}".strip()
        # Normalisation devise
        if currency in ['$']: 
            currency = 'USD'
        if currency in ['€']: 
            currency = 'EUR'
        
        return full_amount, currency
    return None, None

def extract_round_type(text):
    """
    Extrait le type de levée (Seed, Series A, IPO, etc.) via Regex.
    """
    pattern = r'(?i)(pre-seed|seed|series [a-e]|angel round|private equity|ipo)'
    match = re.search(pattern, text)
    if match:
        return match.group(0).title() # Met en majuscule la 1ere lettre
    return None

def extract_investors_and_startup(doc, title):
    """
    Utilise spaCy pour trouver les organisations.
    Logique :
    1. La Startup est souvent une ORG mentionnée dans le Titre.
    2. Les Investisseurs sont des ORG proches de mots clés comme 'led by', 'participation from'.
    """
    investors = set()
    startup = None
    
    # 1. Trouver la startup (Heuristique : ORG présente dans le titre et dans le texte)
    # On analyse le titre avec spaCy
    title_doc = nlp(title)
    title_orgs = [ent.text for ent in title_doc.ents if ent.label_ == "ORG"]
    
    # Si on trouve une ORG dans le titre, c'est probablement la startup
    if title_orgs:
        startup = title_orgs[0]

    # 2. Trouver les investisseurs
    # Mots-clés qui signalent des investisseurs
    investor_triggers = ["led by", "participation from", "investors", "backers", "vc", "firm"]
    
    for sent in doc.sents:
        sent_text = sent.text.lower()
        # Si la phrase contient un mot clé d'investissement
        if any(trigger in sent_text for trigger in investor_triggers):
            for ent in sent.ents:
                if ent.label_ == "ORG":
                    # On évite d'ajouter la startup elle-même ou TechCrunch
                    if ent.text != startup and "TechCrunch" not in ent.text:
                        investors.add(ent.text)

    return startup, list(investors)

def process_articles_spacy():
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            raw_articles = json.load(f)
    except FileNotFoundError:
        print(f"Fichier {INPUT_FILE} introuvable.")
        return

    structured_data = []
    print(f"Analyse de {len(raw_articles)} articles avec spaCy + Regex...")

    for article in raw_articles:
        content = article.get('content', '')
        title = article.get('title', '')
        
        # Passe rapide : Si pas de symbole monétaire ou mot clé "raise/funding", on ignore
        if not re.search(r'(\$|€|raise|funding|invest)', content, re.IGNORECASE):
            continue

        # Analyse NLP (couteux en CPU, mais beaucoup moins qu'un LLM)
        doc = nlp(content[:3000]) # On analyse les 3000 premiers caractères

        # Extraction des champs
        amount, currency = extract_money(content[:500]) # Le montant est souvent au début
        round_type = extract_round_type(title + " " + content[:500])
        startup, investors = extract_investors_and_startup(doc, title)

        # Si on a au moins une startup et un montant, on considère que c'est valide
        if startup and amount:
            structured_article = {
                "title": title,
                "link": article.get('link'),
                "date": article.get('date'),
                "startup": startup,
                "amount": amount,
                "currency": currency,
                "round_type": round_type,
                "investors": investors
            }
            structured_data.append(structured_article)
            print(f"✅ Levée détectée : {startup} ({amount} {currency})")

    # Sauvegarde
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(structured_data, f, ensure_ascii=False, indent=4)

    print(f"\nTerminé. Données sauvegardées dans {OUTPUT_FILE}")

if __name__ == "__main__":
    process_articles_spacy()