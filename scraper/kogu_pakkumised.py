import json
import re
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

KESKUSED = [
    {"name": "Ülemiste Keskus", "city": "Tallinn", "url": "https://www.ulemiste.ee/pakkumised/", "type": "custom"},
    {"name": "Viru Keskus", "city": "Tallinn", "url": "https://virukeskus.com/eripakkumised", "type": "custom"},
    {"name": "Rocca al Mare Kaubanduskeskus", "city": "Tallinn", "url": "https://www.roccaalmare.ee/pakkumised/", "type": "citycon"},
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
    {"name": "Kagukeskus", "city": "Võru", "url": "https://www.kagukeskus.ee/", "type": "custom"},
    {"name": "Auriga", "city": "Kuressaare", "url": "https://auriga.ee/sooduskampaania/", "type": "eften"},
    {"name": "Viimsi Keskus", "city": "Viimsi", "url": "https://viimsikeskus.ee/pakkumised/", "type": "custom"},
    {"name": "Keila Keskus", "city": "Keila", "url": "https://keilakeskus.ee/pakkumised/", "type": "custom"},
    {"name": "Rannarootsi Keskus", "city": "Haapsalu", "url": "https://rannarootsikeskus.ee/pakkumised/", "type": "custom"}
]

def maara_kategooria(tekst):
    t = tekst.lower()
    if any(w in t for w in ["jalats", "kingad", "saapad", "tossud", "sportland", "skechers", "ns king", "rieker", "ecco", "timberland"]):
        return "Jalatsid"
    if any(w in t for w in ["riided", "jope", "kleit", "püksid", "h&m", "zara", "reserved", "lindex", "mood", "sinsay", "cropp", "house", "new yorker", "denim", "jack", "vero moda", "pesu"]):
        return "Riided ja mood"
    if any(w in t for w in ["kosmeetika", "parfüüm", "ilu", "kreem", "ideaal", "douglas", "apotheka", "benu", "südameapteek", "prillid", "instrumentarium", "optika", "apteek", "ripsmetuš", "nahahooldus", "juveel", "ehted"]):
        return "Ilu ja tervis"
    if any(w in t for w in ["telefon", "arvuti", "teler", "euronics", "klick", "telia", "elisa", "tele2", "kõrvaklapid", "elektroonika"]):
        return "Elektroonika ja tehnika"
    if any(w in t for w in ["kohv", "burger", "pizza", "lõuna", "restoran", "kohvik", "toidukaubad", "selver", "rimi", "coop", "sushi", "toit", "pagar", "jäätis", "lido", "eine"]):
        return "Toitlustus ja toidukaubad"
    if any(w in t for w in ["raamat", "mäng", "apollo", "rahva raamat", "lapsed", "xs mänguasjad", "juku", "kino"]):
        return "Raamatud ja vaba aeg"
    if any(w in t for w in ["kodu", "mööbel", "padi", "tekk", "jysk", "hemtex", "sisustus", "pepco", "koduekstra", "apelsin", "lilled", "diivan", "jõuluehted"]):
        return "Kodu ja sisustus"
    return "Muu"

def leia_allahindlus(tekst):
    match = re.search(r'(-\s*\d+\s*%|−\s*\d+\s*%|\d+\s*%\s*soodsam|kuni\s*[-−]?\s*\d+\s*%|2\s*=\s*3|1\s*\+\s*1)', tekst, re.IGNORECASE)
    return match.group(0).replace(" ", "") if match else "Eripakkumine"

def ava_leht(page, url):
    for katse in range(2):
        try:
            page.goto(url, timeout=90000, wait_until="domcontentloaded")
            return
        except Exception as e:
            if katse == 1:
                raise e
            page.wait_for_timeout(3000)

def kraabi_keskus(page, keskus):
    pakkumised = []
    ava_leht(page, keskus["url"])
    
    # Astri lehtedele anname pikema ooteaja
    if keskus["type"] == "astri":
        page.wait_for_timeout(7000)
    else:
        page.wait_for_timeout(5000)

    # Sulgeme küpsiste akna
    for btn_text in ["Nõustun", "Luba kõik", "Accept", "Selge", "Sain aru", "OK", "Olgu"]:
        try:
            btn = page.locator(f"button:has-text('{btn_text}')").first
            if btn.is_visible(timeout=400):
                btn.click()
                page.wait_for_timeout(400)
        except Exception:
            pass

    # Kerime sujuvalt alla, et kõik pildid ja dünaamilised kaardid laeksid
    for pos in [800, 1800, 3000, 4500, 6000]:
        page.mouse.wheel(0, pos)
        page.wait_for_timeout(700)

    # Kogume nii lingiga kaardid KUI KA ilma lingita kaardid (Eften, Auriga, Astri)
    kaardid = page.evaluate("""() => {
        const tulemused = [];
        const selektorid = 'article, [class*="offer"], [class*="campaign"], [class*="pakkumi"], [class*="kampaani"], [class*="card"], main a, .content a';
        const elemendid = Array.from(document.querySelectorAll(selektorid));

        for (const el of elemendid) {
            const tekst = (el.innerText || '').trim();
            if (tekst.length < 15 || tekst.length > 1200) continue;

            // Välistame üldised navigeerimisplokid
            if (el.tagName === 'NAV' || el.closest('header, footer, nav')) continue;

            let href = '';
            if (el.tagName === 'A') {
                href = el.href || '';
            } else {
                const a = el.querySelector('a');
                if (a) href = a.href || '';
            }

            if (href && (href.startsWith('mailto:') || href.startsWith('tel:') || href.includes('#'))) {
                href = '';
            }

            // Otsime pilti
            let imgSrc = '';
            const img = el.querySelector('img');
            if (img) {
                imgSrc = img.currentSrc || img.src || img.getAttribute('data-src') || img.getAttribute('data-lazy-src') || '';
                if (!imgSrc && img.srcset) {
                    imgSrc = img.srcset.split(',')[0].trim().split(' ')[0];
                }
            }
            if (!imgSrc) {
                const bgEl = [el, ...Array.from(el.querySelectorAll('div, span, figure'))].find(node => {
                    const bg = window.getComputedStyle(node).backgroundImage;
                    return bg && bg !== 'none' && bg.includes('url(');
                });
                if (bgEl) {
                    const m = window.getComputedStyle(bgEl).backgroundImage.match(/url\\(["']?(.*?)["']?\\)/);
                    if (m && m[1]) imgSrc = m[1];
                }
            }

            tulemused.push({ href, tekst, imgSrc });
        }
        return tulemused;
    }""")

    keelatud = [
        "privaatsus", "küpsised", "kontakt", "lahtiolekuajad", "kuidas tulla",
        "kinkekaart", "vabad pinnad", "meist", "facebook", "instagram", "youtube",
        "logi sisse", "ostukorv", "parkimine", "majajuht", "linkedin", "tiktok",
        "üldtingimused", "kasutustingimused", "uudiskiri", "tule tööle"
    ]

    nahtud_pealkirjad = set()

    for k in kaardid:
        href = k["href"] or keskus["url"]
        tekst = k["tekst"]
        img_src = k["imgSrc"]

        if any(w in href.lower() or w in tekst.lower() for w in keelatud):
            continue

        read = [r.strip() for r in tekst.split("\n") if len(r.strip()) > 2]
        puhtad = [r for r in read if r.lower() not in [
            "pakkumine", "eripakkumine", "kampaania", "uus", "vaata lähemalt",
            "loe lähemalt", "loe rohkem", "loe vähem", "vaata pakkumist",
            "kõik pakkumised", "kõik kampaaniad", "1. korrus", "2. korrus", "3. korrus"
        ]]
        if not puhtad:
            continue

        if len(puhtad) >= 2:
            pood = puhtad[0][:50]
            pealkiri = puhtad[1][:120]
            kirjeldus = " • ".join(puhtad[1:])[:320]
        else:
            if len(puhtad[0]) < 15:
                continue
            pood = keskus["name"]
            pealkiri = puhtad[0][:120]
            kirjeldus = puhtad[0][:320]

        voti = f"{keskus['name']}_{pealkiri.lower()[:40]}"
        if voti in nahtud_pealkirjad:
            continue
        nahtud_pealkirjad.add(voti)

        if img_src and img_src.startswith("/"):
            domeen = "/".join(keskus["url"].split("/")[:3])
            img_src = domeen + img_src

        pakkumised.append({
            "mall": keskus["name"],
            "city": keskus["city"],
            "store": pood,
            "category": maara_kategooria(" ".join(puhtad)),
            "title": pealkiri,
            "description": kirjeldus,
            "discount": leia_allahindlus(" ".join(puhtad)),
            "validUntil": "Vaata keskuse lehelt",
            "image": img_src if (img_src and img_src.startswith("http")) else "",
            "sourceUrl": href
        })

    return pakkumised

def main():
    koik_pakkumised = []
    aruande_read = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1366, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        for keskus in KESKUSED:
            print(f"Kogun: {keskus['name']}...")
            try:
                leitud = kraabi_keskus(page, keskus)
                koik_pakkumised.extend(leitud)
                aruande_read.append(f"{keskus['name']}: {len(leitud)} pakkumist")
                print(f"  -> {len(leitud)} pakkumist")
            except Exception as e:
                aruande_read.append(f"{keskus['name']}: VIGA ({str(e)[:80]})")
                print(f"  -> Viga: {e}")

        browser.close()

    for idx, item in enumerate(koik_pakkumised, start=1):
        item["id"] = idx

    valjund = {
        "updated_at": datetime.now(timezone.utc).strftime("%d.%m.%Y kell %H:%M UTC"),
        "count": len(koik_pakkumised),
        "summary": aruande_read,
        "offers": koik_pakkumised
    }

    with open("data/pakkumised.json", "w", encoding="utf-8") as f:
        json.dump(valjund, f, ensure_ascii=False, indent=2)
    print(f"Valmis! Kokku {len(koik_pakkumised)} pakkumist.")

if __name__ == "__main__":
    main()
