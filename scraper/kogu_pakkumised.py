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
    if any(w in t for w in ["jalats", "kingad", "saapad", "tossud", "sportland", "skechers", "ns king", "rieker", "ecco"]):
        return "Jalatsid"
    if any(w in t for w in ["riided", "jope", "kleit", "püksid", "h&m", "zara", "reserved", "lindex", "mood", "sinsay", "cropp", "house", "new yorker"]):
        return "Riided ja mood"
    if any(w in t for w in ["kosmeetika", "parfüüm", "ilu", "kreem", "ideaal", "douglas", "apotheka", "benu", "südameapteek", "prillid", "instrumentarium", "norman-optika"]):
        return "Ilu ja tervis"
    if any(w in t for w in ["telefon", "arvuti", "teler", "euronics", "klick", "telia", "elisa", "tele2", "kõrvaklapid"]):
        return "Elektroonika ja tehnika"
    if any(w in t for w in ["kohv", "burger", "pizza", "lõuna", "restoran", "kohvik", "toidukaubad", "selver", "rimi", "coopi", "sushi", "toit"]):
        return "Toitlustus ja toidukaubad"
    if any(w in t for w in ["raamat", "mäng", "apollo", "rahva raamat", "lapsed", "xs mänguasjad", "juku"]):
        return "Raamatud ja vaba aeg"
    if any(w in t for w in ["kodu", "mööbel", "padi", "tekk", "jysk", "hemtex", "sisustus", "pepco", "koduekstra", "apelsin"]):
        return "Kodu ja sisustus"
    return "Muu"

def leia_allahindlus(tekst):
    match = re.search(r'(-\s*\d+\s*%|\d+\s*%\s*soodsam|kuni\s*-?\s*\d+\s*%|2\s*=\s*3|1\s*\+\s*1)', tekst, re.IGNORECASE)
    return match.group(0).replace(" ", "") if match else "Eripakkumine"

def kraabi_astri(page, keskus):
    pakkumised = []
    page.goto(keskus["url"], timeout=45000, wait_until="domcontentloaded")
    page.wait_for_timeout(4000)
    page.mouse.wheel(0, 2500)
    page.wait_for_timeout(2000)

    # Otsime kõiki kaarte ja pakkumiste linke
    elemendid = page.locator("main a[href*='/pakkumised/'], article, [class*='offer'], [class*='Offer']").all()
    print(f"  [Debug] Leiti {len(elemendid)} potentsiaalset elementi lehel {keskus['url']}")

    nahtud_pealkirjad = set()
    for el in elemendid:
        try:
            tekst = el.inner_text().strip()
            read = [r.strip() for r in tekst.split("\n") if len(r.strip()) > 2]
            if not read:
                continue

            # Jätame vahele menüünupud ja kategooriate nimed
            puhtad = [r for r in read if r.lower() not in [
                "pakkumised", "kõik pakkumised", "eripakkumised", "kampaaniad",
                "uus", "vaata lähemalt", "loe rohkem", "filtreeri"
            ]]
            if not puhtad:
                continue

            # Kui kaardil on mitu rida: 1. rida on tavaliselt pood, 2. rida pealkiri
            if len(puhtad) >= 2:
                pood = puhtad[0][:45]
                pealkiri = puhtad[1][:110]
                kirjeldus = " • ".join(puhtad[1:])[:240]
            else:
                # Kui on ainult 1 pikk rida, on see pakkumise sisu (mitte poe nimi)
                if len(puhtad[0]) < 12:
                    continue
                pood = keskus["name"]
                pealkiri = puhtad[0][:110]
                kirjeldus = puhtad[0][:240]

            unikaalne_voti = f"{keskus['name']}_{pealkiri.lower()}"
            if unikaalne_voti in nahtud_pealkirjad:
                continue
            nahtud_pealkirjad.add(unikaalne_voti)

            # Leiame lingi (kas element ise on <a> või selle sees on <a>)
            href = el.get_attribute("href")
            if not href:
                a_tag = el.locator("a").first
                href = a_tag.get_attribute("href") if a_tag.count() > 0 else ""
            full_url = ("https://www.astri.ee" + href) if (href and href.startswith("/")) else (href or keskus["url"])

            # Leiame pildi
            img = el.locator("img").first
            pilt = ""
            if img.count() > 0:
                pilt = img.get_attribute("src") or img.get_attribute("data-src") or ""
            if pilt and pilt.startswith("/"):
                pilt = "https://www.astri.ee" + pilt

            kogu_tekst = " ".join(puhtad)
            pakkumised.append({
                "mall": keskus["name"],
                "city": keskus["city"],
                "store": pood,
                "category": maara_kategooria(kogu_tekst),
                "title": pealkiri,
                "description": kirjeldus,
                "discount": leia_allahindlus(kogu_tekst),
                "validUntil": "Vaata täpsemalt keskuse lehelt",
                "image": pilt or "https://images.unsplash.com/photo-1607082348824-0a96f2a4b9da?w=600&q=80",
                "sourceUrl": full_url
            })
        except Exception:
            continue
    return pakkumised

def main():
    koik_pakkumised = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        
        for keskus in KESKUSED:
            if keskus["type"] == "skip":
                continue
            print(f"Kogun andmeid: {keskus['name']}...")
            try:
                if keskus["type"] == "astri":
                    leitud = kraabi_astri(page, keskus)
                    koik_pakkumised.extend(leitud)
                    print(f"  -> Salvestati {len(leitud)} pakkumist")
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
