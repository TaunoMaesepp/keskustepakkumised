import json
import os
import re
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

KESKUSED = [
    {"name": "Ülemiste Keskus", "city": "Tallinn", "url": "https://www.ulemiste.ee/pakkumised/", "type": "custom"},
    {"name": "Viru Keskus", "city": "Tallinn", "url": "https://virukeskus.com/eripakkumised", "type": "custom"},
    {"name": "Rocca al Mare", "city": "Tallinn", "url": "https://www.roccaalmare.ee/pakkumised/", "type": "citycon"},
    {"name": "Kristiine Keskus", "city": "Tallinn", "url": "https://www.kristiinekeskus.ee/pakkumised", "type": "citycon"},
    {"name": "Lasnamäe Centrum", "city": "Tallinn", "url": "https://lasnamaecentrum.ee/pakkumised/", "type": "custom"},
    {"name": "Solaris", "city": "Tallinn", "url": "https://solaris.ee/pakkumised/", "type": "custom"},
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

def kraabi_keskus(page, keskus):
    pakkumised_dict = {}
    page.goto(keskus["url"], timeout=45000, wait_until="domcontentloaded")
    page.wait_for_timeout(4500 if keskus["type"] in ["astri", "custom", "eften"] else 3500)

    for btn_text in ["Nõustun", "Luba kõik", "Accept", "Accept all", "Selge", "Sain aru", "OK", "Olgu"]:
        try:
            btn = page.locator(f"button:has-text('{btn_text}')").first
            if btn.is_visible(timeout=300):
                btn.click()
                page.wait_for_timeout(300)
        except Exception:
            pass

    # Vajuta vajadusel "Lae rohkem" / "Näita veel" nuppe kuni 5 korda
    for _ in range(5):
        leitud_nupp = False
        for tekst_nupp in ["Lae rohkem", "Näita rohkem", "Näita veel", "Rohkem pakkumisi", "Load more", "Show more"]:
            try:
                btn = page.locator(f"button:has-text('{tekst_nupp}'), a:has-text('{tekst_nupp}')").first
                if btn.is_visible(timeout=400):
                    btn.click()
                    page.wait_for_timeout(1200)
                    leitud_nupp = True
                    break
            except Exception:
                pass
        if not leitud_nupp:
            break

    # Dünaamiline kerimine kuni lehe tegeliku lõpuni
    eelmine_korgus = 0
    for _ in range(10):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(700)
        uus_korgus = page.evaluate("document.body.scrollHeight")
        if uus_korgus == eelmine_korgus:
            break
        eelmine_korgus = uus_korgus

    kaardid = page.evaluate("""() => {
        function leiaPilt(konteiner) {
            if (!konteiner) return '';
            const img = konteiner.querySelector('img');
            if (img) {
                const kandidaadid = [
                    img.currentSrc,
                    img.getAttribute('data-src'),
                    img.getAttribute('data-lazy-src'),
                    img.getAttribute('data-original'),
                    img.src
                ];
                for (const c of kandidaadid) {
                    if (c && !c.startsWith('data:image/svg') && !c.includes('placeholder') && c.length > 5) {
                        return c;
                    }
                }
                if (img.srcset) {
                    const esimene = img.srcset.split(',')[0].trim().split(' ')[0];
                    if (esimene && !esimene.startsWith('data:')) return esimene;
                }
            }
            const source = konteiner.querySelector('source[srcset]');
            if (source && source.srcset) {
                const esimene = source.srcset.split(',')[0].trim().split(' ')[0];
                if (esimene && !esimene.startsWith('data:')) return esimene;
            }
            const styleEl = konteiner.querySelector('[style*="background-image"], [style*="url("]');
            if (styleEl) {
                const st = styleEl.getAttribute('style') || '';
                const m = st.match(/url\\(["']?(.*?)["']?\\)/);
                if (m && m[1] && !m[1].includes('data:image/svg')) return m[1];
            }
            const bgAttrEl = konteiner.querySelector('[data-bg], [data-background], [data-background-image]');
            if (bgAttrEl) {
                const val = bgAttrEl.getAttribute('data-bg') || bgAttrEl.getAttribute('data-background') || bgAttrEl.getAttribute('data-background-image');
                if (val && val.length > 5) return val;
            }
            const koik = [konteiner, ...Array.from(konteiner.querySelectorAll('div, span, figure, a'))];
            for (const node of koik) {
                const bg = window.getComputedStyle(node).backgroundImage;
                if (bg && bg !== 'none' && bg.includes('url(') && !bg.includes('data:image/svg')) {
                    const m = bg.match(/url\\(["']?(.*?)["']?\\)/);
                    if (m && m[1]) return m[1];
                }
            }
            return '';
        }

        const tulemused = [];
        const selektorid = 'article, [class*="offer"], [class*="campaign"], [class*="pakkumi"], [class*="kampaani"], [class*="card"], [class*="item"], [class*="promo"], main a, section a, .content a';
        const elemendid = Array.from(document.querySelectorAll(selektorid));

        for (const el of elemendid) {
            const tekst = (el.innerText || '').trim();
            if (tekst.length < 10 || tekst.length > 1200) continue;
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

            // Otsime pilti elemendist ja kuni 3 taset vanem-elementidest (Astri/Auriga jaoks)
            let imgSrc = leiaPilt(el);
            if (!imgSrc) {
                let p = el.parentElement;
                for (let i = 0; i < 3 && p; i++) {
                    if ((p.innerText || '').length < 1500) {
                        imgSrc = leiaPilt(p);
                        if (imgSrc) break;
                    }
                    p = p.parentElement;
                }
            }

            tulemused.push({ href, tekst, imgSrc });
        }
        return tulemused;
    }""")

    # Pargi Keskuse eripüüdja: kampaaniad on ilma tekstita piltidena (/campaign-pictures/)
    if "pargikeskus.ee" in keskus["url"]:
        pargi_pildid = page.evaluate("""() => {
            const tulemused = [];
            const lingid = Array.from(document.querySelectorAll('a[href*="campaign-pictures"], img[src*="campaign-pictures"]'));
            const nahtud = new Set();
            for (const el of lingid) {
                let src = el.tagName === 'IMG' ? (el.getAttribute('src') || el.src) : (el.getAttribute('href') || el.href);
                if (!src || nahtud.has(src)) continue;
                nahtud.add(src);
                
                let pood = '';
                const konteiner = el.closest('.module_column, article, .builder-posts-wrap > div, .tb_text_wrap');
                if (konteiner) {
                    const pealkiriEl = konteiner.querySelector('h2, h3, h4, strong');
                    if (pealkiriEl) pood = pealkiriEl.innerText.trim();
                }
                tulemused.push({ src, pood });
            }
            return tulemused;
        }""")
        domeen = "/".join(keskus["url"].split("/")[:3])
        for idx, pp in enumerate(pargi_pildid, start=1):
            img_url = pp["src"]
            if img_url.startswith("/"):
                img_url = domeen + img_url
            
            pood_nimi = (pp["pood"] or "").strip()
            if not pood_nimi or "kampaania" in pood_nimi.lower() or "sooduspakkumised" in pood_nimi.lower() or len(pood_nimi) > 40:
                pood_nimi = "Pargi Keskus"

            pakkumised_dict[f"pargi_{img_url}"] = {
                "mall": keskus["name"],
                "city": keskus["city"],
                "store": pood_nimi,
                "category": maara_kategooria(pood_nimi),
                "title": f"Kampaaniapakkumine #{idx}",
                "description": "Vaata sooduspakkumist pildilt.",
                "discount": "Eripakkumine",
                "validUntil": "Vaata keskuse lehelt",
                "image": img_url,
                "sourceUrl": keskus["url"]
            }

    # Auriga eripüüdja: haarab kõik sooduskampaania kaardid ja pildid ka lühikese tekstiga
    if "auriga.ee" in keskus["url"]:
        auriga_kaardid = page.evaluate("""() => {
            const tulemused = [];
            const elemendid = Array.from(document.querySelectorAll('.module_column, article, .builder-posts-wrap > div, [class*="kampaani"], [class*="pakkumi"]'));
            const nahtudImg = new Set();
            for (const el of elemendid) {
                if (el.closest('header, footer, nav')) continue;
                const img = el.querySelector('img');
                if (!img) continue;
                const src = img.currentSrc || img.getAttribute('data-src') || img.getAttribute('data-lazy-src') || img.src || '';
                if (!src || src.includes('logo') || src.startsWith('data:image/svg') || nahtudImg.has(src)) continue;
                nahtudImg.add(src);

                let tekst = (el.innerText || '').trim();
                if (!tekst) tekst = (img.getAttribute('alt') || img.getAttribute('title') || '').trim();
                const a = el.querySelector('a');
                const href = a ? (a.href || '') : '';
                tulemused.push({ src, tekst, href });
            }
            return tulemused;
        }""")
        domeen = "/".join(keskus["url"].split("/")[:3])
        for idx, ak in enumerate(auriga_kaardid, start=1):
            img_url = ak["src"]
            if img_url.startswith("//"):
                img_url = "https:" + img_url
            elif img_url.startswith("/"):
                img_url = domeen + img_url

            read = [r.strip() for r in ak["tekst"].split("\n") if len(r.strip()) > 2]
            pood = read[0][:50] if read else "Auriga"
            pealkiri = read[1][:120] if len(read) >= 2 else (read[0][:120] if read else f"Auriga pakkumine #{idx}")
            kirjeldus = " • ".join(read[1:])[:320] if len(read) >= 2 else "Vaata sooduspakkumist pildilt."
            href = ak["href"] if ak["href"].startswith("http") else keskus["url"]

            pakkumised_dict[f"auriga_{img_url}"] = {
                "mall": keskus["name"],
                "city": keskus["city"],
                "store": pood,
                "category": maara_kategooria(ak["tekst"]),
                "title": pealkiri,
                "description": kirjeldus,
                "discount": leia_allahindlus(ak["tekst"]),
                "validUntil": "Vaata keskuse lehelt",
                "image": img_url,
                "sourceUrl": href
            }

    # Järve Keskuse eripüüdja: vajutab laadimisnuppe ja eristab pakkumisi URL-i / pildi järgi
    if "jarvekeskus.ee" in keskus["url"]:
        for _ in range(10):
            leitud_nupp = False
            for txt in ["Lae rohkem", "Laadi rohkem", "Kuva rohkem", "Näita rohkem", "Näita veel", "Vaata veel", "Rohkem pakkumisi"]:
                try:
                    btn = page.locator(f"button:has-text('{txt}'), a:has-text('{txt}')").first
                    if btn.is_visible(timeout=500):
                        btn.click()
                        page.wait_for_timeout(1200)
                        leitud_nupp = True
                        break
                except Exception:
                    pass
            if not leitud_nupp:
                break

        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(1000)

        jarve_kaardid = page.evaluate("""() => {
            const tulemused = [];
            const elemendid = Array.from(document.querySelectorAll('article, [class*="offer"], [class*="pakkumi"], [class*="campaign"], [class*="card"], [class*="post"], main a'));
            const nahtud = new Set();
            for (const el of elemendid) {
                if (el.closest('header, footer, nav')) continue;
                const a = el.tagName === 'A' ? el : el.querySelector('a');
                const href = a ? (a.href || '') : '';
                const img = el.querySelector('img');
                const src = img ? (img.currentSrc || img.getAttribute('data-src') || img.getAttribute('data-lazy-src') || img.src || '') : '';
                const tekst = (el.innerText || '').trim();

                if (tekst.length < 5 && !src) continue;
                const voti = href && href !== document.location.href ? href : (src || tekst.slice(0, 40));
                if (nahtud.has(voti)) continue;
                nahtud.add(voti);

                tulemused.push({ href, src, tekst });
            }
            return tulemused;
        }""")
        domeen = "/".join(keskus["url"].split("/")[:3])
        for idx, jk in enumerate(jarve_kaardid, start=1):
            href = jk["href"] or keskus["url"]
            if any(w in href.lower() for w in ["privaatsus", "kontakt", "parkimine", "facebook", "instagram", "kinkekaart", "lahtioleku"]):
                continue
            img_url = jk["src"]
            if img_url.startswith("//"):
                img_url = "https:" + img_url
            elif img_url.startswith("/"):
                img_url = domeen + img_url
            if not img_url.startswith("http"):
                img_url = ""

            read = [r.strip() for r in jk["tekst"].split("\n") if len(r.strip()) > 2]
            if not read and not img_url:
                continue
            pood = read[0][:50] if read else "Järve Keskus"
            pealkiri = read[1][:120] if len(read) >= 2 else (read[0][:120] if read else f"Järve Keskuse pakkumine #{idx}")
            kirjeldus = " • ".join(read[1:])[:320] if len(read) >= 2 else (read[0][:320] if read else "Vaata pakkumist Järve Keskuse lehelt.")

            voti = f"jarve_{href.split('?')[0].rstrip('/').lower()}" if href != keskus["url"] else f"jarve_{img_url or pealkiri[:30]}"
            pakkumised_dict[voti] = {
                "mall": keskus["name"],
                "city": keskus["city"],
                "store": pood,
                "category": maara_kategooria(jk["tekst"]),
                "title": pealkiri,
                "description": kirjeldus,
                "discount": leia_allahindlus(jk["tekst"]),
                "validUntil": "Vaata keskuse lehelt",
                "image": img_url,
                "sourceUrl": href
            }

    keelatud = [
        "privaatsus", "küpsised", "kontakt", "lahtiolekuajad", "kuidas tulla",
        "kinkekaart", "vabad pinnad", "meist", "facebook", "instagram", "youtube",
        "logi sisse", "ostukorv", "parkimine", "majajuht", "linkedin", "tiktok",
        "üldtingimused", "kasutustingimused", "uudiskiri", "tule tööle"
    ]

    for k in kaardid:
        href = k["href"] or keskus["url"]
        tekst = k["tekst"]
        img_src = (k["imgSrc"] or "").strip()

        if any(w in href.lower() for w in keelatud):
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
            if len(puhtad[0]) < 10:
                continue
            pood = keskus["name"]
            pealkiri = puhtad[0][:120]
            kirjeldus = puhtad[0][:320]

        domeen = "/".join(keskus["url"].split("/")[:3])
        if img_src.startswith("//"):
            img_src = "https:" + img_src
        elif img_src.startswith("/"):
            img_src = domeen + img_src
        if not img_src.startswith("http"):
            img_src = ""

        # Puhastame URL-i, pealkirja ja poe nime duplikaatide vältimiseks
        puhas_href = href.split("?")[0].split("#")[0].rstrip("/").lower()
        puhas_pealkiri = re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z0-9äöüõÄÖÜÕ ]", "", pealkiri.lower())).strip()
        puhas_pood = re.sub(r"\s+", " ", pood.lower()).strip()

        # Erand: Goldtime I ja Goldtime II (Lõunakeskus, Rocca al Mare, Kristiine Keskus)
        on_goldtime_erand = (
            ("goldtime i" in puhas_pood or "goldtime ii" in puhas_pood or "goldtime" in puhas_pood)
            and keskus["name"] in ["Lõunakeskus", "Rocca al Mare", "Kristiine Keskus"]
        )

        if on_goldtime_erand:
            voti = f"gt_{keskus['name']}_{puhas_pood}_{puhas_href}_{puhas_pealkiri[:30]}"
        elif len(puhas_pealkiri) >= 12:
            voti = f"txt_{keskus['name']}_{puhas_pealkiri[:45]}"
        else:
            voti = f"url_{puhas_href}"

        uus_kirje = {
            "mall": keskus["name"],
            "city": keskus["city"],
            "store": pood,
            "category": maara_kategooria(" ".join(puhtad)),
            "title": pealkiri,
            "description": kirjeldus,
            "discount": leia_allahindlus(" ".join(puhtad)),
            "validUntil": "Vaata keskuse lehelt",
            "image": img_src,
            "sourceUrl": href
        }

        if voti not in pakkumised_dict:
            pakkumised_dict[voti] = uus_kirje
        else:
            olemas = pakkumised_dict[voti]
            uuel_pilt = bool(img_src)
            vanal_pilt = bool(olemas["image"])
            if (uuel_pilt and not vanal_pilt) or (uuel_pilt == vanal_pilt and len(kirjeldus) > len(olemas["description"])):
                pakkumised_dict[voti] = uus_kirje

    return list(pakkumised_dict.values())

def main():
    koik_pakkumised = []
    aruande_read = []

    vanad_keskuse_kaupa = {}
    json_tee = "data/pakkumised.json"
    if os.path.exists(json_tee):
        try:
            with open(json_tee, "r", encoding="utf-8") as f:
                vana_data = json.load(f)
            for item in vana_data.get("offers", []):
                m = item.get("mall", "")
                if m:
                    vanad_keskuse_kaupa.setdefault(m, []).append(item)
        except Exception as e:
            print(f"Hoiatus: eelmist faili ei õnnestunud lugeda: {e}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1366, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        for keskus in KESKUSED:
            nimi = keskus["name"]
            print(f"Kogun: {nimi}...")
            try:
                leitud = kraabi_keskus(page, keskus)
                if len(leitud) > 0:
                    koik_pakkumised.extend(leitud)
                    aruande_read.append(f"{nimi}: {len(leitud)} pakkumist")
                    print(f"  -> {len(leitud)} pakkumist")
                elif nimi in vanad_keskuse_kaupa:
                    vanad = vanad_keskuse_kaupa[nimi]
                    koik_pakkumised.extend(vanad)
                    aruande_read.append(f"{nimi}: 0 uut (säilitati {len(vanad)} eelmist)")
                    print(f"  -> 0 uut, säilitati {len(vanad)} eelmist")
                else:
                    aruande_read.append(f"{nimi}: 0 pakkumist")
                    print("  -> 0 pakkumist")
            except Exception as e:
                if nimi in vanad_keskuse_kaupa:
                    vanad = vanad_keskuse_kaupa[nimi]
                    koik_pakkumised.extend(vanad)
                    aruande_read.append(f"{nimi}: VIGA (säilitati {len(vanad)} eelmist)")
                    print(f"  -> Viga ({e}), säilitati {len(vanad)} eelmist")
                else:
                    aruande_read.append(f"{nimi}: VIGA ({str(e)[:60]})")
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

    with open(json_tee, "w", encoding="utf-8") as f:
        json.dump(valjund, f, ensure_ascii=False, indent=2)
    print(f"Valmis! Kokku {len(koik_pakkumised)} pakkumist.")

if __name__ == "__main__":
    main()
