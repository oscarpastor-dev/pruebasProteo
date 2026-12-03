import os
import requests
from flask import Flask, request, Response

app = Flask(__name__)

# URL fija de tu DevTunnel local (sobrescribible desde Azure App Settings si cambia en el futuro)
TARGET_URL = os.environ.get("TARGET_URL", "https://mn50v57n-8000.brs.devtunnels.ms").rstrip("/")

EXCLUDED_HEADERS = {
    "content-encoding",
    "content-length",
    "transfer-encoding",
    "connection",
    "host",
}

@app.route("/_health")
def health():
    return "OK", 200

@app.route("/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
@app.route("/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
def proxy(path):
    target = f"{TARGET_URL}/{path}"

    # Copia cabeceras del cliente y ajusta Origin/Referer para evitar bloqueos del backend local
    forward_headers = {
        k: v for k, v in request.headers.items() if k.lower() not in EXCLUDED_HEADERS
    }
    forward_headers["X-Forwarded-Host"] = request.host
    forward_headers["X-Forwarded-Proto"] = "https"

    if "Origin" in forward_headers:
        forward_headers["Origin"] = TARGET_URL
    if "Referer" in forward_headers:
        forward_headers["Referer"] = forward_headers["Referer"].replace(f"https://{request.host}", TARGET_URL)

    try:
        resp = requests.request(
            method=request.method,
            url=target,
            headers=forward_headers,
            params=request.args,
            data=request.get_data(),
            cookies=request.cookies,
            allow_redirects=False,
            timeout=120,  # 2 minutos de espera para procesos pesados de OpenCV o Hugging Face
        )
    except requests.RequestException as e:
        return Response(f"Error conectando con el servidor local (DevTunnel): {e}", status=502)

    # Reemplaza cualquier referencia interna al túnel por la URL limpia de Azure
    content = resp.content
    content_type = resp.headers.get("Content-Type", "")
    if any(t in content_type for t in ("text/html", "application/javascript", "text/javascript", "application/json")):
        content = content.replace(TARGET_URL.encode("utf-8"), f"https://{request.host}".encode("utf-8"))

    response_headers = []
    for name, value in resp.raw.headers.items():
        if name.lower() in EXCLUDED_HEADERS:
            continue
        if name.lower() == "location":
            value = value.replace(TARGET_URL, f"https://{request.host}")
        response_headers.append((name, value))

    return Response(content, status=resp.status_code, headers=response_headers)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)

    return Response(resp.content, status=resp.status_code, headers=response_headers)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
