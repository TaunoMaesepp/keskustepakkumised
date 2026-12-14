import json
import re
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

KESKUSED = [
    {"name": "Lõunakeskus", "city": "Tartu", "url": "https://www.astri.ee/lounakeskus/pakkumised/", "type": "astri"},
    {"name": "Pärnu Keskus", "city": "Pärnu", "url": "https://www.astri.ee/parnu-keskus/pakkumised/", "type": "astri"},
    {"name": "Astri Keskus", "city": "Narva", "url": "https://www.astri.ee/astri-keskus/pakkumised/", "type": "astri"},
    {"name": "Fama Keskus", "city": "Narva", "url": "https://www.astri.ee/fama/pakkumised/", "type": "astri"},
    {"name": "Ülemiste Keskus", "city": "Tallinn", "url": "https://www.ulemiste.ee/pakkumised/", "type": "ulemiste"},
    {"name": "Viru Keskus", "city": "Tallinn", "url": "https://virukeskus.com/eripakkumised", "type": "viru"},
    {"name": "Tasku Keskus", "city": "Tartu", "url": "https://tasku.ee/pakkumised/", "type": "tasku"}
]

def maara_kategooria(tekst):
    t = tekst.lower()
    if any(w in t for w in ["jalats", "kingad", "saapad", "tossud", "sportland", "skechers", "ns king", "rieker", "ecco"]):
        return "Jalatsid"
    if any(w in t for w in ["riided", "jope", "kleit", "püksid", "h&m", "zara", "reserved", "lindex", "mood", "sinsay", "cropp", "house", "new yorker"]):
        return "Riided ja mood"
    if any(w in t for w in ["kosmeetika", "parfüüm", "ilu", "kreem", "ideaal", "douglas", "apotheka", "benu", "südameapteek", "prillid", "instrumentarium"]):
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

def kraabi_universaalne(page, keskus):
    pakkumised = []
    page.goto(keskus["url"], timeout=45000, wait_until="domcontentloaded")
    page.wait_for_timeout(4000)
    
    # Sulgeme küpsiste akna, kui see ette jääb
    for btn_text in ["Nõustun", "Luba kõik", "Accept", "Selge", "Sain aru"]:
        try:
            btn = page.locator(f"button:has-text('{btn_text}')").first
            if btn.is_visible(timeout=500):
                btn.click()
                page.wait_for_timeout(500)
        except Exception:
            pass

    page.mouse.wheel(0, 3000)
    page.wait_for_timeout(2000)

    # Loeme JavaScriptiga otse lehe DOM-ist kõik lingid, millel on sisu või pilt
    toor_andmed = page.evaluate("""() => {
        const tulemused = [];
        const lingid = Array.from(document.querySelectorAll('a'));
        for (const a of lingid) {
            const href = a.href || '';
            const tekst = (a.innerText || '').trim();
            const img = a.querySelector('img');
            const imgSrc = img ? (img.currentSrc || img.src || img.getAttribute('data-src') || '') : '';
            if (href && tekst.length > 10 && !href.includes('#')) {
                tulemused.push({ href, tekst, imgSrc });
            }
        }
        return {
            title: document.title,
            url: window.location.href,
            totalLinks: lingid.length,
            items: tulemused
        };
    }""")

    debug_info = f"Leht: {toor_andmed['title']} | Linke kokku: {toor_andmed['totalLinks']} | Tekstiga linke: {len(toor_andmed['items'])}"
    print(f"  [Debug] {debug_info}")

    keelatud_sonad = [
        "privaatsus", "küpsised", "kontakt", "lahtiolekuajad", "kuidas tulla",
        "kinkekaart", "kauplused", "söögikohad", "vabad pinnad", "meist",
        "facebook", "instagram", "youtube", "logi sisse", "ostukorv"
    ]

    nahtud = set()
    for item in toor_andmed["items"]:
        href = item["href"]
        tekst = item["tekst"]
        img_src = item["imgSrc"]

        # Jätame vahele avalehe ja jaluse lingid
        if href.rstrip("/") == keskus["url"].rstrip("/"):
            continue
        if any(k in href.lower() or k in tekst.lower() for k in keelatud_sonad):
            continue

        # Astri puhul võtame ainult selle keskuse pakkumiste alamlehed
        if keskus["type"] == "astri" and "/pakkumised/" not in href:
            continue

        read = [r.strip() for r in tekst.split("\n") if len(r.strip()) > 2]
        puhtad = [r for r in read if r.lower() not in ["pakkumine", "eripakkumine", "kampaania", "uus", "vaata lähemalt"]]
        if not puhtad:
            continue

        if len(puhtad) >= 2:
            pood = puhtad[0][:45]
            pealkiri = puhtad[1][:110]
            kirjeldus = " • ".join(puhtad[1:])[:240]
        else:
            if len(puhtad[0]) < 15:
                continue
            pood = keskus["name"]
            pealkiri = puhtad[0][:110]
            kirjeldus = puhtad[0][:240]

        voti = f"{keskus['name']}_{pealkiri.lower()}"
        if voti in nahtud:
            continue
        nahtud.add(voti)

        pakkumised.append({
            "mall": keskus["name"],
            "city": keskus["city"],
            "store": pood,
            "category": maara_kategooria(" ".join(puhtad)),
            "title": pealkiri,
            "description": kirjeldus,
            "discount": leia_allahindlus(" ".join(puhtad)),
            "validUntil": "Vaata keskuse lehelt",
            "image": img_src if img_src.startswith("http") else "https://placehold.co/600x400/e2e8f0/475569?text=Sooduspakkumine",
            "sourceUrl": href
        })

    return pakkumised, debug_info

def main():
    koik_pakkumised = []
    debug_logi = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        for keskus in KESKUSED:
            print(f"Kogun andmeid: {keskus['name']}...")
            try:
                leitud, info = kraabi_universaalne(page, keskus)
                koik_pakkumised.extend(leitud)
                debug_logi.append(f"{keskus['name']}: {info} -> Leiti {len(leitud)}")
            except Exception as e:
                err = f"{keskus['name']}: VIGA - {str(e)[:120]}"
                print(f"  -> {err}")
                debug_logi.append(err)

        browser.close()

    for idx, item in enumerate(koik_pakkumised, start=1):
        item["id"] = idx

    valjund = {
        "updated_at": datetime.now(timezone.utc).strftime("%d.%m.%Y kell %H:%M UTC"),
        "count": len(koik_pakkumised),
        "debug": debug_logi,
        "offers": koik_pakkumised
    }

    with open("data/pakkumised.json", "w", encoding="utf-8") as f:
        json.dump(valjund, f, ensure_ascii=False, indent=2)
    print(f"Valmis! Kokku salvestati {len(koik_pakkumised)} pakkumist.")

if __name__ == "__main__":
    main()
