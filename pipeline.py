"""Project triage, first-party feedback and temporary opportunity cache."""
import csv
import html
import io
import json
import re
import time
import zipfile
from pathlib import Path

import services

TARGET = 1_000_000
FEED = "https://www.freelancer.com/api/projects/0.1/projects/active/?limit=50&job_details=true&full_description=true&query="
# No third-party project details in SQLite, logs or the generated archives.
_cache = (0, [])
OFFERS = {
    "clean": ("Làm sạch CSV", "trim fields and remove exact duplicate rows",
              "Which columns identify duplicates, and should the first or last record win?",
              "name,city\n Ada ,Berlin\nAda,Berlin\nMinh,Hanoi\n"),
    "reconcile": ("Đối soát hai danh sách", "compare two ID lists and flag missing or repeated IDs",
                  "What is the shared key and how should multiple occurrences be counted?",
                  "left,right\nA,A\nA,B\nC,C\n"),
    "convert": ("Chuyển JSON sang CSV", "turn a JSON array into a consistent CSV table",
                "Do you need nested values preserved or split into separate columns?",
                '[{"id":1,"city":"Hanoi"},{"id":2,"label":"test"}]'),
}


def sample(kind):
    title, scope, question, data = OFFERS[kind]
    if kind == "convert":
        rows = services.convert(json.loads(data))
    else:
        rows = getattr(services, kind)(list(csv.reader(io.StringIO(data))))
    out = io.StringIO()
    csv.writer(out).writerows([services.safe(v) for v in row] for row in rows)
    return out.getvalue()


def pack(kind):
    services.check()
    _, scope, _, data = OFFERS[kind]
    filename = "sample.json" if kind == "convert" else "sample.csv"
    info = (f"Offline demo: {scope}.\nPython 3.11+, standard library only.\n"
            f"python3 services.py {kind} {filename} result.csv\n"
            "Compare result.csv to expected.csv. Synthetic data, UTF-8, headers required.\n"
            "Use copies, never originals. Formula-like fields are prefixed with an apostrophe.\n"
            "CSV only for spreadsheets. Export XLSX first. No macros, formatting or fuzzy matching.\n")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(Path(__file__).with_name("services.py"), "services.py")
        z.writestr("README.txt", info)
        z.writestr(filename, data)
        z.writestr("expected.csv", sample(kind))
    return buf.getvalue()


def plain(text):
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", str(text or ""))).split())


LIMIT = re.compile(r"\b(?:on[- ]site|in[- ]person|hybrid role|relocat\w*|right to work|"
                   r"work authori[sz]ation|must (?:live|reside|be based)|based (?:only |anywhere )?(?:in|within)|"
                   r"(?:remote|residents?|candidates?|freelancers?) (?:only )?(?:in|from|within) (?!hundreds|thousands|all over|around the world|anywhere|all countries)|"
                   r"(?:india|usa?|uk|canada|europe|australia)[ -](?:only|remote)|"
                   r"remote\s*[-–—:]+\s*(?:india|usa?|uk|canada|australia|europe))\b", re.I)
RISK = re.compile(r"\b(?:telegram|whats\s?app|upfront fee|pay to apply|security deposit|"
                  r"crypto|wallet|passwords?|captcha|scrap\w+|exploit\w*|malware|bypass|hacking|"
                  r"spam(?! applicants)|fake reviews?|no ai|without ai|human only|impersonat\w*|exam|homework|"
                  r"lead generation|personal data|betting|airdrop|mass email|remote desktop)\b", re.I)


def restriction(location, text):
    if LIMIT.search(text):
        return "Điều kiện địa lý hoặc hiện diện"
    if location and not re.fullmatch(r"(?:worldwide|global|anywhere|remote|remote worldwide)", location.strip(), re.I):
        return "Kiểm tra địa bàn"
    return "Toàn cầu" if re.search(r"worldwide|anywhere in the world|globally", location+" "+text, re.I) else "Chưa rõ địa bàn"


def memory(db):
    result = {}
    for k, (name, *_) in OFFERS.items():
        positive, negative = db.execute("""select count(case when outcome='good' then 1 end),
            count(case when outcome='skip' then 1 end) from outcomes where skill=?""", (k,)).fetchone()
        total = db.execute("""select coalesce(sum(amount),0) from ledger join allocation
                              on ledger.id=allocation.entry where skill=?""", (k,)).fetchone()[0]
        # Smoothed preference, bounded so a few votes cannot overrule hard exclusions.
        weight = round(12*(positive-negative)/(positive+negative+4)) + (4 if total > 0 else 0)
        result[k] = dict(name=name, good=positive, skip=negative, net=total, weight=weight,
                         sample=sample(k))
    return result


def classify(p, now):
    if (p.get("status") != "active" or p.get("frontend_project_status") != "open"
            or any(p.get(k) for k in ("deleted", "nonpublic", "local", "hireme", "nda_details"))):
        return
    slug = p.get("seo_url", "")
    if not re.fullmatch(r"[\w-]+/[\w-]+", slug):
        return
    age = now-int(p["submitdate"])
    ttl = min(7, int(p.get("bidperiod") or 7))*86400-age
    if age < -300 or ttl <= 0:
        return
    title = plain(p["title"])[:170]
    text = (title+" "+plain(p.get("description") or p.get("preview_description"))).lower()
    if RISK.search(text) or LIMIT.search(text):
        return
    table = r"\b(csv|xlsx?|excel|spreadsheet\w*|google sheets?|tablas? excel)\b"
    if not re.search(table, text):
        return
    if re.search(r"\b(json|jsonl)\b", text) and re.search(r"convert|export|transform|to csv", text):
        kind = "convert"
    elif re.search(r"reconcil|compar\w*|match(?:ing)? (?:two|records)|cross[- ]check", text):
        kind = "reconcile"
    elif re.search(r"clean(?:ing|up|se)?\b|dedup|de-dup|duplicat|standardiz|data entry|formatting", text):
        kind = "clean"
    else:
        return
    budget = p.get("budget") or {}
    currency = (p.get("currency") or {}).get("code", "")
    low, high = budget.get("minimum"), budget.get("maximum")
    if not low or not high or not 0 < float(low) <= float(high) or not re.fullmatch("[A-Z]{3}", currency):
        return
    fixed = p.get("type") == "fixed"
    funded = bool(p.get("active_prepaid_milestone"))
    bids = (p.get("bid_stats") or {}).get("bid_count")
    focused = bool(re.search(table, title.lower()) or re.search("dedup|reconcil|data clean", title.lower()))
    if not focused or re.search(r"pdf|ocr|cctv|cold calling|manual entry|\bon[- ]site|lead list|audio|handwritten|video|scanned|contact data", title, re.I):
        return
    if re.search(r"\b(?:pdfs?|scanned|handwritten|ocr)\b", text):
        return
    complex_job = bool(re.search(r"\b(?:daily|weekly|ongoing|macros?|vba|full[- ]time|dashboard|crm|mobile app|phone calls?|android|website|manual|native speaker|power bi)\b", text))
    if kind == "clean" and not re.search(r"clean|dedup|duplicat|standardiz|trim|normaliz", text):
        complex_job = True
    if re.search(r"\b(?:mis|reports?|formulas?|charts?|forecasting)\b", title, re.I):
        complex_job = True
    fit = 30 + 18*focused + 12*fixed + 10*(age < 86400) + 16*funded - 24*complex_job
    if isinstance(bids, int):
        fit += 5 if bids < 15 else -6 if bids >= 70 else 0
    _, scope, question, _ = OFFERS[kind]
    draft = (f"Hi, regarding “{title}”, I can propose a small pilot to {scope}. "
             f"{question} Please share a sanitized example and the expected result on this platform. "
             "I suggest validating a small CSV sample together before agreeing on the full scope, "
             "price and a funded milestone. Does that cover the part you want to start with?")
    language = "EN"
    if p.get("language") == "es":
        language = "ES"
        offer = {
            "reconcile": "comparar dos columnas de identificadores y listar coincidencias, ausencias y diferencias de recuento",
            "clean": "normalizar los espacios y eliminar filas idénticas de un CSV",
            "convert": "convertir una lista JSON en una tabla CSV"
        }[kind]
        draft = (f"Hola, para «{title}» propongo una prueba breve: {offer}. "
                 "El resultado sería un CSV que se puede abrir en Excel. "
                 "¿Podría compartir en la plataforma una muestra anonimizada y el resultado esperado? "
                 "Así podemos confirmar el alcance, el precio y un hito financiado antes de comenzar.")
    return dict(title=title, kind=kind, base=fit, language=language, focused=focused, complex=complex_job,
                url="https://www.freelancer.com/projects/"+slug, expires=now+ttl,
                started=int(p["submitdate"]), funded=funded, bids=bids, draft=draft,
                budget=f"{low:g}–{high:g} {currency}" + ("" if fixed else "/h"),
                fixed=fixed, question=question)


def discover(fetch):
    global _cache
    now = int(time.time())
    if now-_cache[0] < 1800:
        return "Đã dùng bộ nhớ tạm, không gọi lại nguồn trong 30 phút"
    projects = {}
    available = 0
    for query in ("excel", "csv", "data%20cleaning"):
        try:
            feed = fetch(FEED+query)["result"]["projects"]
        except Exception:
            continue
        if not isinstance(feed, list):
            raise ValueError("Unexpected project response")
        available += 1
        for p in feed:
            try:
                item = classify(p, now)
                if item:
                    projects[p["id"]] = item
            except (ValueError, KeyError, AttributeError, TypeError, OverflowError):
                continue
    if not available:
        raise ValueError("No project source")
    # Observed demand by service, not a credit rating for a country.
    for item in projects.values():
        activity = sum(1 for other in projects.values() if other["kind"] == item["kind"]
                       and now-other["started"] <= 86400)
        item["activity"] = activity
        item["base"] += min(5, activity)
    _cache = (now, list(projects.values()))
    return f"Đã lọc {available}/3 truy vấn · chuẩn bị đề xuất thử nghiệm"


def opportunities(weights):
    stamp, items = _cache
    now = int(time.time())
    if now-stamp >= 21600:
        return []
    result = []
    for item in items:
        if item["expires"] > now:
            score = item["base"] + weights[item["kind"]]["weight"]
            result.append(dict(item, score=score, hours=max(0, (now-item["started"])//3600)))
    return sorted(result, key=lambda p: (-p["score"], -p["started"]))[:20]
