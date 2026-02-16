import requests
from bs4 import BeautifulSoup
import json
import time
import random

RSS_URL = "https://techcrunch.com/category/venture/feed/"
OUTPUT_FILE = "techcrunch_data_raw_20.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

def get_article_content(url):
    """
    Scraping profond : récupère le contenu textuel complet de l'article.
    Cité dans le rapport section 3.2.2 
    """
    try:
        # Pause aléatoire pour éviter le blocage (Simulate Human Behavior) [cite: 88]
        time.sleep(random.uniform(1, 3)) 
        
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code != 200:
            return None
            
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Sélecteur générique pour le contenu (à adapter si TechCrunch change son DOM)
        # Souvent dans une classe 'entry-content' ou 'wp-block-post-content'
        content_div = soup.find('div', class_='wp-block-post-content') or soup.find('div', class_='entry-content')
        
        if content_div:
            return content_div.get_text(separator="\n").strip()
        return None
    except Exception as e:
        print(f"Erreur scraping {url}: {e}")
        return None

def scrape_rss_feed():
    print(f"Connexion au flux RSS : {RSS_URL}...")
    try:
        response = requests.get(RSS_URL, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(response.content, 'xml')
        items = soup.find_all('item')
        
        articles_data = []
        
        # Limiter à 5 articles pour le test (pour aller vite)
        for item in items[:20]: 
            title = item.title.text
            link = item.link.text
            pub_date = item.pubDate.text
            
            print(f"Traitement de : {title}")
            
            # 1. Récupération du texte complet (Scraping Profond)
            full_text = get_article_content(link)
            
            if full_text:
                 articles_data.append({
                    "title": title,
                    "link": link,
                    "date": pub_date,
                    "content": full_text  # On stocke le texte complet pour le NLP
                })

        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(articles_data, f, ensure_ascii=False, indent=4)
            
        print(f"Scraping terminé. {len(articles_data)} articles sauvegardés.")

    except Exception as e:
        print(f"Erreur globale : {e}")

if __name__ == "__main__":
    scrape_rss_feed()