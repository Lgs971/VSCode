import requests
from bs4 import BeautifulSoup
import pandas as pd
import time

url_base = "https://www.pagesjaunes.fr/annuaire/departement/guadeloupe-971/masseurs-kinesitherapeutes"

headers = {
    "User-Agent": "Mozilla/5.0"
}

resultats = []

for page in range(1, 6):  # adapter le nombre de pages
    url = f"{url_base}?page={page}"

    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        print(f"Erreur page {page} - HTTP {response.status_code}")
        continue

    soup = BeautifulSoup(response.text, "html.parser")

    fiches = soup.find_all("li")

    for fiche in fiches:
        try:
            nom = fiche.find("a").get_text(strip=True)
            adresse = fiche.get_text(" ", strip=True)

            resultats.append({
                "Nom": nom,
                "Adresse": adresse
            })
        except:
            pass

    time.sleep(2)

df = pd.DataFrame(resultats)
df.to_csv("kines_guadeloupe.csv", index=False, encoding="utf-8-sig")

print(f"{len(df)} kinés exportés")