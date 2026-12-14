import json
import re
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

KESKUSED = [
    {"name": "Ülemiste Keskus", "city": "Tallinn", "url": "https://www.ulemiste.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Viru Keskus", "city": "Tallinn", "url": "https://virukeskus.com/eripakkumised", "type": "custom", "slug": ""},
    {"name": "Rocca al Mare", "city": "Tallinn", "url": "https://www.roccaalmare.ee/pakkumised/", "type": "citycon", "slug": ""},
    {"name": "Kristiine Keskus", "city": "Tallinn", "url": "https://www.kristiinekeskus.ee/pakkumised", "type": "citycon", "slug": ""},
    {"name": "Lasnamäe Centrum", "city": "Tallinn", "url": "https://lasnamaecentrum.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Nautica", "city": "Tallinn", "url": "https://www.nautica.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Järve Keskus", "city": "Tallinn", "url": "https://jarvekeskus.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Magistral", "city": "Tallinn", "url": "https://magistral.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Lõunakeskus", "city": "Tartu", "url": "https://www.astri.ee/lounakeskus/pakkumised/", "type": "astri", "slug": "/lounakeskus/pakkumised/"},
    {"name": "Tartu Kaubamaja", "city": "Tartu", "url": "https://www.tartukaubamaja.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Tasku Keskus", "city": "Tartu", "url": "https://tasku.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Pärnu Keskus", "city": "Pärnu", "url": "https://www.astri.ee/parnu-keskus/pakkumised/", "type": "astri", "slug": "/parnu-keskus/pakkumised/"},
    {"name": "Kaubamajakas", "city": "Pärnu", "url": "https://kaubamajakas.ee/kauplused-ja-esindused/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Port Artur 2", "city": "Pärnu", "url": "https://portartur.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Astri Keskus", "city": "Narva", "url": "https://www.astri.ee/astri-keskus/pakkumised/", "type": "astri", "slug": "/astri-keskus/pakkumised/"},
    {"name": "Fama Keskus", "city": "Narva", "url": "https://www.astri.ee/fama/pakkumised/", "type": "astri", "slug": "/fama/pakkumised/"},
    {"name": "Uku Keskus", "city": "Viljandi", "url": "https://ukukeskus.ee/kampaaniad/", "type": "eften", "slug": ""},
    {"name": "Pargi Keskus", "city": "Jõhvi", "url": "https://pargikeskus.ee/kampaaniad/", "type": "eften", "slug": ""},
    {"name": "Põhjakeskus", "city": "Rakvere", "url": "https://www.pohjakeskus.ee/kampaaniad/", "type": "eften", "slug": ""},
    {"name": "Kagukeskus", "city": "Võru", "url": "https://www.kagukeskus.ee/", "type": "skip", "slug": ""},
    {"name": "Auriga", "city": "Kuressaare", "url": "https://auriga.ee/", "type": "skip", "slug": ""},
    {"name": "Viimsi Keskus", "city": "Viimsi", "url": "https://viimsikeskus.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Keila Keskus", "city": "Keila", "url": "https://keilakeskus.ee/pakkumised/", "type": "custom", "slug": ""},
    {"name": "Rannarootsi Keskus", "city": "Haapsalu", "url": "https://rannarootsikeskus.ee/pakkumised/", "type": "custom", "slug": ""}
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
    page.goto(keskus["url"], timeout=45000, wait_until="networkidle")
    page.wait_for_timeout(2500)
    
    # Kerime veidi alla, et laisalt laetavad (lazy-load) pildid ja kaardid ilmuksid
    page.mouse.wheel(0, 1500)
    page.wait_for_timeout(1500)

    slug = keskus["slug"]
    lingid = page.locator(f"a[href*='{slug}']").all()
    
    nahtud_lingid = set()
    for link_el in lingid:
        try:
            href = link_el.get_attribute("href") or ""
            # Välistame pealehe enda lingi ja kategooriate filtrid
            if href.rstrip("/") == slug.rstrip("/") or "?" in href or "#" in href:
                continue
            if href in nahtud_lingid:
                continue
            
            read = [r.strip() for r in link_el.inner_text().split("\n") if len(r.strip()) > 1]
            if len(read) < 2:
                continue

            nahtud_lingid.add(href)
            full_url = "https://www.astri.ee" + href if href.startswith("/") else href

            # Astri kaardil on tavaliselt: [Poe nimi või silt, Pealkiri, Kirjeldus/kuupäev]
            # Filtreerime välja üldised sildid nagu "Pakkumine" või "Uus"
            puhtad_read = [r for r in read if r.lower() not in ["pakkumine", "eripakkumine", "kampaania", "uus"]]
            if not puhtad_read:
                continue

            pood = puhtad_read[0][:45]
            pealkiri = puhtad_read[1][:110] if len(puhtad_read) > 1 else puhtad_read[0][:110]
            kirjeldus = " • ".join(puhtad_read[1:])[:240] if len(puhtad_read) > 1 else pealkiri
            kogu_tekst = " ".join(puhtad_read)

            # Otsime pilti lingi seest või selle vahetust ümbrusest
            img = link_el.locator("img").first
            pilt = ""
            if img.count() > 0:
                pilt = img.get_attribute("src") or img.get_attribute("data-src") or ""
            if pilt and pilt.startswith("/"):
                pilt = "https://www.astri.ee" + pilt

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
        context = browser.new_context(viewport={"width": 1280, "height": 900})
        page = context.new_page()
        
        for keskus in KESKUSED:
            if keskus["type"] == "skip":
                continue
            print(f"Kogun andmeid: {keskus['name']}...")
            try:
                if keskus["type"] == "astri":
                    leitud = kraabi_astri(page, keskus)
                    koik_pakkumised.extend(leitud)
                    print(f"  -> Leiti {len(leitud)} unikaalset pakkumist")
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
