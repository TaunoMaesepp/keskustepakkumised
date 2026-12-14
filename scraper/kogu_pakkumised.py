import json
import re
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

KESKUSED = [
    {"name": "Ülemiste Keskus", "city": "Tallinn", "url": "https://www.ulemiste.ee/pakkumised/", "type": "custom"},
    {"name": "Viru Keskus", "city": "Tallinn", "url": "https://virukeskus.com/eripakkumised", "type": "custom"},
    {"name": "Rocca al Mare", "city": "Tallinn", "url": "https://www.roccaalmare.ee/pakkumised/", "type": "citycon"},
    {"name": "Kristiine Keskus", "city": "Tallinn", "url": "https://www.kristiinekeskus.ee/pakkumised", "type": "citycon"},
    {"name": "Lasnamäe Centrum", "city": "Tallinn", "url": "https://lasnamaecentrum.ee/pakkumised/", "type": "custom"},
    {"name": "Nautica", "city": "Tallinn", "url": "https://www.nautica.ee/pakkumised/", "type": "custom"},
    {"name": "Järve Keskus", "city": "Tallinn", "url": "https://jarvekeskus.ee/pakkumised/", "type": "custom"},
    {"name": "Magistral", "city": "Tallinn", "url": "https://magistral.ee/pakkumised/", "type": "custom"},
    {"name": "Lõunakeskus", "city": "Tartu", "url": "https://www.astri.ee/lounakeskus/pakkumised/", "type": "astri"},
    {"name": "Tartu Kaubamaja", "city": "Tartu", "url": "https://www.tartukaubamaja.ee/pakkumised/", "type": "custom"},
    {"name": "Tasku Keskus", "city": "Tartu", "url": "https://tasku.ee/pakkumised/", "type": "custom"},
    {"name": "Pärnu Keskus", "city": "Pärnu", "url": "https://www.astri.ee/parnu-keskus/pakkumised/", "type": "astri"},
    {"name": "Kaubamajakas", "city": "Pärnu", "url": "https://kaubamajakas.ee/kauplused-ja-esindused/pakkumised/", "type": "custom"},
    {"name": "Port Artur 2", "city": "Pärnu", "url": "https://portartur.ee/pakkumised/", "type": "custom"},
    {"name": "Astri Keskus", "city": "Narva", "url": "https://www.astri.ee/astri-keskus/pakkumised/", "type": "astri"},
    {"name": "Fama Keskus", "city": "Narva", "url": "https://www.astri.ee/fama/pakkumised/", "type": "astri"},
    {"name": "Uku Keskus", "city": "Viljandi", "url": "https://ukukeskus.ee/kampaaniad/", "type": "eften"},
    {"name": "Pargi Keskus", "city": "Jõhvi", "url": "https://pargikeskus.ee/kampaaniad/", "type": "eften"},
    {"name": "Põhjakeskus", "city": "Rakvere", "url": "https://www.pohjakeskus.ee/kampaaniad/", "type": "eften"},
    {"name": "Kagukeskus", "city": "Võru", "url": "https://www.kagukeskus.ee/", "type": "skip"},
    {"name": "Auriga", "city": "Kuressaare", "url": "https://auriga.ee/", "type": "skip"},
    {"name": "Viimsi Keskus", "city": "Viimsi", "url": "https://viimsikeskus.ee/pakkumised/", "type": "custom"},
    {"name": "Keila Keskus", "city": "Keila", "url": "https://keilakeskus.ee/pakkumised/", "type": "custom"},
    {"name": "Rannarootsi Keskus", "city": "Haapsalu", "url": "https://rannarootsikeskus.ee/pakkumised/", "type": "custom"}
]

def maara_kategooria(tekst):
    t = tekst.lower()
    if any(w in t for w in ["jalats", "kingad", "saapad", "tossud", "sportland", "skechers", "ns king"]):
        return "Jalatsid"
    if any(w in t for w in ["riided", "jope", "kleit", "püksid", "h&m", "zara", "reserved", "lindex", "mood"]):
        return "Riided ja mood"
    if any(w in t for w in ["kosmeetika", "parfüüm", "ilu", "kreem", "ideaal", "douglas", "apotheka"]):
        return "Ilu ja tervis"
    if any(w in t for w in ["telefon", "arvuti", "teler", "euronics", "klick", "telia", "elisa"]):
        return "Elektroonika ja tehnika"
    if any(w in t for w in ["kohv", "burger", "pizza", "lõuna", "restoran", "kohvik", "toidukaubad", "selver", "rimi"]):
        return "Toitlustus ja toidukaubad"
    if any(w in t for w in ["raamat", "mäng", "apollo", "rahva raamat", "lapsed"]):
        return "Raamatud ja vaba aeg"
    if any(w in t for w in ["kodu", "mööbel", "padi", "tekk", "jysk", "hemtex", "sisustus"]):
        return "Kodu ja sisustus"
    return "Muu"

def leia_allahindlus(tekst):
    match = re.search(r'(-\d+%|\d+%\s*soodsam|kuni\s*-\d+%)', tekst, re.IGNORECASE)
    return match.group(0) if match else "Eripakkumine"

def kraabi_astri(page, keskus):
    pakkumised = []
    page.goto(keskus["url"], timeout=30000)
    page.wait_for_timeout(2000)
    kaardid = page.locator("article, .offer-card, a[href*='/pakkumised/']").all()
    
    nahtud = set()
    for kaart in kaardid:
        try:
            pealkiri = kaart.inner_text().strip().split("\n")[0]
            if len(pealkiri) < 4 or pealkiri in nahtud:
                continue
            nahtud.add(pealkiri)
            
            img = kaart.locator("img").first
            pilt = img.get_attribute("src") if img.count() > 0 else ""
            if pilt and pilt.startswith("/"):
                pilt = "https://www.astri.ee" + pilt
                
            link = kaart.get_attribute("href") or keskus["url"]
            if link.startswith("/"):
                link = "https://www.astri.ee" + link

            pakkumised.append({
                "mall": keskus["name"],
                "city": keskus["city"],
                "store": pealkiri.split(" - ")[0][:40],
                "category": maara_kategooria(pealkiri),
                "title": pealkiri[:100],
                "description": pealkiri,
                "discount": leia_allahindlus(pealkiri),
                "validUntil": "Kampaania kehtib keskuses",
                "image": pilt or "https://images.unsplash.com/photo-1607082348824-0a96f2a4b9da?w=600&q=80",
                "sourceUrl": link
            })
        except Exception:
            continue
    return pakkumised

def main():
    koik_pakkumised = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        for keskus in KESKUSED:
            if keskus["type"] == "skip":
                continue
            print(f"Kogun andmeid: {keskus['name']}...")
            try:
                if keskus["type"] == "astri":
                    leitud = kraabi_astri(page, keskus)
                    koik_pakkumised.extend(leitud)
                    print(f"  -> Leiti {len(leitud)} pakkumist")
            except Exception as e:
                print(f"  -> Viga ({keskus['name']}): {e}")
                
        browser.close()

    for idx, item in enumerate(koik_pakkumised, start=1):
        item["id"] = idx

    valjund = {
        "updated_at": datetime.now(timezone.utc).strftime("%d.%m.%Y kell %H:%M UTC"),
        "count": len(koik_pakkumised),
        "offers": koik_pakkumised
    }

    with open("data/pakkumised.json", "w", encoding="utf-8") as f:
        json.dump(valjund, f, ensure_ascii=False, indent=2)
    print(f"Valmis! Kokku salvestati {len(koik_pakkumised)} pakkumist.")

if __name__ == "__main__":
    main()
