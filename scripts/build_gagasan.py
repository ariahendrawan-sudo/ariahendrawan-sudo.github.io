#!/usr/bin/env python3
"""
Membuat halaman Gagasan dari berkas Markdown di folder tulisan/.

  tulisan/<slug>.md  ->  gagasan/<slug>/index.html
  semua tulisan      ->  gagasan/index.html, dan alamatnya ditambahkan ke sitemap.xml

Gaya, font, dan ikon diambil dari template.html agar tampilan selalu seragam.
Dijalankan setelah prerender.py (yang menulis ulang sitemap.xml).
Kebutuhan: pip install markdown
"""
import datetime
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote

import markdown

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://ariahendrawan-sudo.github.io/"
BULAN = ("Januari Februari Maret April Mei Juni Juli Agustus September "
         "Oktober November Desember").split()
WAJIB = ("judul", "tanggal", "topik", "ringkasan")
esc = html.escape

CSS = """
.gwrap{max-width:760px}
.ghead{padding-block:var(--s7) var(--s6)}
.ghead h1{font-size:clamp(2rem,5vw,3.1rem);font-weight:800;letter-spacing:-.02em}
.ghead .lede{margin-top:var(--s4)}
.gmeta{font-size:.88rem;color:var(--muted);margin-top:var(--s4)}
.tl{list-style:none;margin:0;padding:0;border-top:2px solid var(--ink)}
.tl li{padding-block:var(--s5);border-bottom:1px solid var(--line)}
.tl h2{font-size:1.45rem;line-height:1.25}
.tl h2 a{color:var(--ink);text-decoration:none}
.tl h2 a:hover{color:var(--accent);text-decoration:underline}
.tl p{margin-top:var(--s2)}
.tl .gmeta{margin-top:var(--s3)}
.isi{font-size:1.09rem;line-height:1.75}
.isi>*+*{margin-top:1.15em}
.isi h2{font-size:1.5rem;margin-top:1.8em}
.isi h2+*{margin-top:.6em}
.isi ul,.isi ol{padding-left:1.4rem;margin-bottom:0}
.isi li+li{margin-top:.4em}
.isi blockquote{margin-inline:0;padding:var(--s4) var(--s5);background:var(--accent-soft);border-radius:var(--r)}
.isi img{max-width:100%;height:auto;border-radius:var(--r)}
.isi .tbl{overflow-x:auto}
.isi table{width:100%;border-collapse:collapse;font-size:.97rem;line-height:1.5}
.isi th,.isi td{text-align:left;vertical-align:top;padding:.65rem .75rem .65rem 0;border-bottom:1px solid var(--line)}
.isi th{border-bottom:2px solid var(--ink)}
.bagi{display:flex;flex-wrap:wrap;gap:var(--s3);margin-top:var(--s7);padding-top:var(--s5);border-top:1px solid var(--line)}
.bagi a,.bagi button{font:inherit;font-size:.92rem;padding:.5rem .9rem;border:1px solid var(--line);border-radius:var(--r);background:var(--surface);color:var(--ink);text-decoration:none;cursor:pointer}
.bagi a:hover,.bagi button:hover{border-color:var(--accent)}
nav a[aria-current]{color:var(--ink);font-weight:600}
"""


def baca(p):
    m = re.match(r"---\s*\n(.*?)\n---\s*\n(.*)", p.read_text(encoding="utf-8-sig").replace("\r\n", "\n"), re.S)
    if not m:
        raise SystemExit(f"{p.name}: bagian keterangan di antara tanda --- tidak ditemukan")
    d = {}
    for ln in m[1].splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            d[k.strip().lower()] = v.strip()
    kurang = [k for k in WAJIB if not d.get(k)]
    if kurang:
        raise SystemExit(f"{p.name}: belum diisi: {', '.join(kurang)}")
    try:
        t = datetime.date.fromisoformat(d["tanggal"])
    except ValueError:
        raise SystemExit(f"{p.name}: tanggal harus berformat TTTT-BB-HH, misalnya 2026-12-27")
    if not re.fullmatch(r"[a-z0-9-]+", p.stem):
        raise SystemExit(f"{p.name}: nama berkas hanya boleh huruf kecil, angka, dan tanda hubung")
    isi = markdown.markdown(m[2], extensions=["tables", "footnotes", "sane_lists"])
    d["isi"] = isi.replace("<table>", '<div class="tbl"><table>').replace("</table>", "</table></div>")
    d.update(slug=p.stem, tgl=f"{t.day} {BULAN[t.month - 1]} {t.year}",
             menit=max(1, round(len(m[2].split()) / 200)), url=f"{SITE}gagasan/{p.stem}/")
    return d


def halaman(judul, ringkas, url, badan, tipe, ld):
    tpl = (ROOT / "template.html").read_text(encoding="utf-8")
    gaya = re.search(r"<style>(.*?)</style>", tpl, re.S)[1]
    aset = "\n".join(re.findall(r'<link rel="(?:icon|preconnect|stylesheet)".*?>(?=\s*\n)', tpl))
    csp = re.search(r'<meta http-equiv="Content-Security-Policy".*?>', tpl)[0]
    nav = re.search(r'<header class="top">.*?</header>', tpl, re.S)[0].replace('href="#', 'href="/#')
    nav = nav.replace('<a href="/gagasan/">', '<a href="/gagasan/" aria-current="page">')
    j, r = esc(judul), esc(ringkas)
    return f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{csp}
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{j} | Aria Hendrawan</title>
<meta name="description" content="{r}">
<link rel="canonical" href="{url}">
<meta name="author" content="Dr. Aria Hendrawan, S.T., M.Kom.">
<meta property="og:type" content="{tipe}">
<meta property="og:site_name" content="Aria Hendrawan">
<meta property="og:locale" content="id_ID">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{j}">
<meta property="og:description" content="{r}">
<meta name="twitter:card" content="summary">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>
{aset}
<style>{gaya}{CSS}</style>
</head>
<body>
{nav}
<main class="wrap gwrap">
{badan}
</main>
<footer><div class="wrap gwrap"><span>© Aria Hendrawan · Fakultas Teknologi Informasi dan Komunikasi, Universitas Semarang</span></div></footer>
</body>
</html>
"""


def main():
    semua = [baca(p) for p in sorted((ROOT / "tulisan").glob("*.md"))]
    tulisan = sorted((d for d in semua if d.get("draf", "").lower() != "ya"),
                     key=lambda d: d["tanggal"], reverse=True)
    out = ROOT / "gagasan"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    orang = {"@type": "Person", "@id": SITE + "#person", "name": "Aria Hendrawan", "url": SITE}

    for d in tulisan:
        wa = "https://wa.me/?text=" + quote(f"{d['judul']} {d['url']}")
        badan = f"""<article>
<header class="ghead"><h1>{esc(d['judul'])}</h1>
<p class="lede">{esc(d['ringkasan'])}</p>
<p class="gmeta">Aria Hendrawan · <time datetime="{d['tanggal']}">{d['tgl']}</time> · {esc(d['topik'])} · {d['menit']} menit baca</p></header>
<div class="isi">{d['isi']}</div>
</article>
<div class="bagi"><a href="{esc(wa)}" target="_blank" rel="noopener">Bagikan ke WhatsApp</a>
<button type="button" onclick="navigator.clipboard.writeText('{d['url']}').then(()=>this.textContent='Tautan tersalin')">Salin tautan</button>
<a href="/gagasan/">Semua tulisan</a></div>"""
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": d["judul"],
              "description": d["ringkasan"], "datePublished": d["tanggal"], "inLanguage": "id",
              "url": d["url"], "author": orang}
        (out / d["slug"]).mkdir()
        (out / d["slug"] / "index.html").write_text(
            halaman(d["judul"], d["ringkasan"], d["url"], badan, "article", ld), encoding="utf-8")

    ringkas = ("Tulisan tentang kecerdasan artifisial, pendidikan, dan masyarakat, "
               "dalam bahasa yang mudah diikuti siapa saja.")
    butir = "\n".join(f"""<li><h2><a href="/gagasan/{d['slug']}/">{esc(d['judul'])}</a></h2>
<p>{esc(d['ringkasan'])}</p>
<p class="gmeta"><time datetime="{d['tanggal']}">{d['tgl']}</time> · {esc(d['topik'])} · {d['menit']} menit baca</p></li>""" for d in tulisan)
    badan = f"""<header class="ghead"><h1>Gagasan</h1><p class="lede">{ringkas}</p></header>
<ul class="tl">{butir or '<li>Belum ada tulisan.</li>'}</ul>"""
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "Gagasan",
          "url": SITE + "gagasan/", "inLanguage": "id", "author": orang}
    (out / "index.html").write_text(
        halaman("Gagasan", ringkas, SITE + "gagasan/", badan, "website", ld), encoding="utf-8")

    sm = ROOT / "sitemap.xml"
    x = re.sub(r"  <url>\n    <loc>[^<]*/gagasan/.*?</url>\n", "", sm.read_text(encoding="utf-8"), flags=re.S)
    baru = [(SITE + "gagasan/", tulisan[0]["tanggal"])] if tulisan else []
    baru += [(d["url"], d["tanggal"]) for d in tulisan]
    blok = "".join(f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{t}</lastmod>\n  </url>\n" for u, t in baru)
    sm.write_text(x.replace("</urlset>", blok + "</urlset>"), encoding="utf-8")
    print(f"gagasan: {len(tulisan)} tulisan terbit, {len(semua) - len(tulisan)} draf")


if __name__ == "__main__":
    main()
