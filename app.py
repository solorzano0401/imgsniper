"""
IMG SNIPER — Backend Flask
Escanea páginas web y sirve imágenes para descarga
"""

import os
import re
import io
import time
import zipfile
import urllib.parse
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}

EXTENSIONES_IMAGEN = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp",
    ".svg", ".bmp", ".tiff", ".avif", ".ico"
}

TIMEOUT = 12


def url_es_imagen(url: str) -> bool:
    path = urllib.parse.urlparse(url).path.lower()
    ext = Path(path).suffix
    return ext in EXTENSIONES_IMAGEN or not ext


def obtener_meta(url: str) -> dict:
    """HEAD request para obtener tamaño y tipo de una imagen."""
    try:
        r = requests.head(url, headers=HEADERS, timeout=6, allow_redirects=True)
        ct = r.headers.get("Content-Type", "")
        cl = r.headers.get("Content-Length", 0)
        size_kb = round(int(cl) / 1024, 1) if cl else None
        es_imagen = "image" in ct or url_es_imagen(url)
        return {"valid": es_imagen, "size_kb": size_kb, "content_type": ct}
    except Exception:
        return {"valid": True, "size_kb": None, "content_type": ""}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/scan", methods=["POST"])
def scan():
    data = request.get_json()
    url_pagina = (data or {}).get("url", "").strip()

    if not url_pagina:
        return jsonify({"error": "URL requerida"}), 400

    if not url_pagina.startswith(("http://", "https://")):
        url_pagina = "https://" + url_pagina

    # ── Descargar HTML ────────────────────────────────────────────────────
    try:
        resp = requests.get(url_pagina, headers=HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "No se pudo conectar. Verifica la URL."}), 502
    except requests.exceptions.Timeout:
        return jsonify({"error": "La página tardó demasiado en responder."}), 504
    except requests.exceptions.HTTPError as e:
        return jsonify({"error": f"Error HTTP {e.response.status_code}"}), 502
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    soup = BeautifulSoup(resp.text, "html.parser")
    base = urllib.parse.urlparse(url_pagina)
    base_url = f"{base.scheme}://{base.netloc}"

    urls_vistas = set()
    imagenes = []

    def agregar(url_img, alt="", fuente=""):
        abs_url = urllib.parse.urljoin(base_url, url_img.strip())
        if abs_url and abs_url not in urls_vistas and url_es_imagen(abs_url):
            urls_vistas.add(abs_url)
            nombre = Path(urllib.parse.urlparse(abs_url).path).name or "imagen"
            imagenes.append({
                "url": abs_url,
                "alt": alt[:80] or "Sin descripción",
                "fuente": fuente,
                "nombre": nombre,
                "size_kb": None,
            })

    # 1) <img>
    for tag in soup.find_all("img"):
        for attr in ("src", "data-src", "data-lazy-src", "data-original",
                     "data-lazy", "data-image"):
            src = tag.get(attr, "").strip()
            if src and not src.startswith("data:"):
                agregar(src, tag.get("alt", ""), "img")

    # 2) <source> dentro de <picture>
    for tag in soup.find_all("source"):
        srcset = tag.get("srcset", "")
        for part in srcset.split(","):
            src = part.strip().split()[0]
            if src:
                agregar(src, "", "picture")

    # 3) Meta OG / Twitter
    for meta in soup.find_all("meta"):
        prop = (meta.get("property", "") + meta.get("name", "")).lower()
        if "image" in prop:
            content = meta.get("content", "").strip()
            if content and content.startswith("http"):
                agregar(content, f"meta:{prop}", "meta")

    # 4) CSS background-image inline
    for tag in soup.find_all(style=True):
        matches = re.findall(
            r'url\(["\']?(https?://[^"\')\s]+)["\']?\)', tag["style"]
        )
        for m in matches:
            agregar(m, "", "css")

    # ── Enriquecer con tamaños (hasta 60 imágenes para no tardar) ────────
    for img in imagenes[:60]:
        meta = obtener_meta(img["url"])
        if not meta["valid"]:
            continue
        img["size_kb"] = meta["size_kb"]

    imagenes_validas = [img for img in imagenes[:60]]

    return jsonify({
        "total": len(imagenes_validas),
        "pagina": url_pagina,
        "imagenes": imagenes_validas,
    })


@app.route("/api/proxy-image")
def proxy_image():
    """Sirve una imagen remota como blob para preview en el navegador."""
    url = request.args.get("url", "")
    if not url:
        return jsonify({"error": "URL requerida"}), 400
    try:
        r = requests.get(url, headers=HEADERS, timeout=10, stream=True)
        r.raise_for_status()
        ct = r.headers.get("Content-Type", "image/jpeg")
        return send_file(io.BytesIO(r.content), mimetype=ct)
    except Exception:
        return jsonify({"error": "No se pudo cargar la imagen"}), 502


@app.route("/api/download-zip", methods=["POST"])
def download_zip():
    """Descarga las URLs seleccionadas y las empaqueta en un ZIP."""
    data = request.get_json()
    urls = (data or {}).get("urls", [])
    if not urls:
        return jsonify({"error": "Sin URLs"}), 400

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        nombres_usados = set()
        for i, url in enumerate(urls[:100], start=1):
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                r.raise_for_status()
                nombre = Path(urllib.parse.urlparse(url).path).name or f"imagen_{i}"
                nombre = "".join(c for c in nombre if c.isalnum() or c in "._-")[:60]
                if not nombre or nombre in nombres_usados:
                    ext = Path(urllib.parse.urlparse(url).path).suffix or ".jpg"
                    nombre = f"imagen_{i}{ext}"
                nombres_usados.add(nombre)
                zf.writestr(nombre, r.content)
            except Exception:
                pass  # silently skip failed images

    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name="imagenes_descargadas.zip",
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
