#!/usr/bin/env python3
"""Contrôles automatiques du site (lot 109). Échoue (code 1) si une règle d'AGENTS.md vérifiable par machine n'est pas tenue."""
import glob, json, os, re, sys, tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
errors = []
def err(f, msg): errors.append(f"::error file={f}::{msg}")

pages = sorted(glob.glob("*.html")) + sorted(glob.glob("**/*.html", recursive=True))
pages = sorted(set(p for p in pages if not p.startswith(("node_modules/", ".git/"))))
redirects = set()
try:
    for r in tomllib.load(open("netlify.toml", "rb")).get("redirects", []):
        redirects.add(r["from"].rstrip("/") or "/")
except Exception as e:
    err("netlify.toml", f"lecture impossible : {e}")

def exists(path):
    path = path.split("#")[0].split("?")[0]
    if path in ("", "/"): return True
    p = path.lstrip("/")
    if path.rstrip("/") in redirects: return True
    return any(os.path.exists(c) for c in (p, p + ".html", os.path.join(p, "index.html")))

versions = {}
for f in pages:
    s = open(f, encoding="utf-8").read()
    # 1. JSON-LD valide
    for i, block in enumerate(re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)):
        try:
            data = json.loads(block)
        except Exception as e:
            err(f, f"JSON-LD n°{i+1} invalide : {e}"); continue
        if "aggregateRating" in block:
            err(f, "aggregateRating interdit (aucun faux avis, AGENTS.md)")
    # 2. Liens internes
    for href in re.findall(r'href="(/[^"]*)"', s):
        if href.startswith("//"): continue
        if not exists(href): err(f, f"lien interne cassé : {href}")
    # 3. Version de tracking.js (cache Cloudflare)
    for v in re.findall(r'tracking\.js\?v=(\d+)', s):
        versions.setdefault(v, []).append(f)
    if "tracking.js" in s and not re.search(r'tracking\.js\?v=\d{8}', s):
        err(f, "tracking.js chargé sans version ?v=AAAAMMJJ (cache Cloudflare)")
    # 4. Adresse officielle
    if re.search(r"samedi (?:de )?9 h (?:à|–) 15 h", s, re.I): err(f, "ancien horaire du samedi (9 h – 15 h) : l'horaire officiel est 9 h – 16 h")
    if re.search(r"Flash[^.]{0,80}(50\s?%|60 jours)", s): err(f, "ancienne règle de crédit du Diagnostic Flash (50 % / 60 jours) : la règle est 75 000 FCFA entièrement déduits sous 30 jours")
    if re.search(r"logbessou", s, re.I): err(f, "adresse obsolète « Logbessou » : l'adresse officielle est Bessengue")
    # 5. Pages santé : vocabulaire
    if re.search(r"careflow|clinique", f, re.I) and re.search(r"\bpatients?\b", s, re.I):
        err(f, "le mot « patient » est interdit sur les pages CareFlow et cliniques")
if len(versions) > 1:
    err("assets/tracking.js", "versions différentes de tracking.js : " + ", ".join(f"{v} ({len(p)} pages)" for v, p in versions.items()))

# 6. Plan du site : chaque URL pointe vers une page existante
if os.path.exists("sitemap.xml"):
    for loc in re.findall(r"<loc>https://happi-el-consulting\.com(/[^<]*)</loc>", open("sitemap.xml", encoding="utf-8").read()):
        if not exists(loc): err("sitemap.xml", f"URL sans page : {loc}")

# 7. Mêmes prix et mêmes faits sur l'accueil, la fiche en bref et llms.txt
llms = open("llms.txt", encoding="utf-8").read() if os.path.exists("llms.txt") else ""
norm = lambda t: re.sub(r"(\d)(?:\s|&nbsp;| | )(?=\d{3}\b)", r"\1 ", t)
llms_n = norm(llms)
for fait, fichiers in {
    "75 000": ["index.html", "happi-el-en-bref.html", "llms.txt"],
    "350 000": ["index.html", "llms.txt", "sprint-marketing-strategique-pme-cameroun.html"],
    "1 500 000": ["index.html", "llms.txt", "sprint-marketing-strategique-pme-cameroun.html"],
    "Bessengue": ["happi-el-en-bref.html", "llms.txt", "mentions-legales.html"],
    "CM-DLA-03-2026-A10-00688": ["llms.txt", "happi-el-en-bref.html"],
    "face Hôtel Lewat, boulevard de la République": ["index.html", "happi-el-en-bref.html", "llms.txt", "mentions-legales.html"],
    "samedi 9 h – 16 h": ["index.html", "happi-el-en-bref.html", "llms.txt"],
}.items():
    for f in fichiers:
        if os.path.exists(f) and fait not in norm(open(f, encoding="utf-8").read()):
            err(f, f"fait attendu absent : « {fait} » (cohérence site / llms.txt / fiche en bref)")

for e in errors: print(e)
print(f"Contrôles du site : {len(pages)} pages, {len(errors)} erreur(s)")
sys.exit(1 if errors else 0)
