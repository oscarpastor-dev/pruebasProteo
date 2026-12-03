import os
import requests
from flask import Flask, request, Response

app = Flask(__name__)

TARGET_URL = os.environ.get("TARGET_URL", "https://devtunnels.ms").rstrip("/")

# Cabeceras HTTP internas que no deben reenviarse directamente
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

    # Copia las cabeceras del navegador y fuerza el Host del túnel
    forward_headers = {
        k: v for k, v in request.headers.items() if k.lower() not in EXCLUDED_HEADERS
    }
    forward_headers["X-Forwarded-Host"] = request.host
    forward_headers["X-Forwarded-Proto"] = "https"

    try:
        resp = requests.request(
            method=request.method,
            url=target,
            headers=forward_headers,
            params=request.args,
            data=request.get_data(),
            cookies=request.cookies,
            allow_redirects=False,
            timeout=60,
        )
    except requests.RequestException as e:
        return Response(f"Error conectando con el servidor local (DevTunnel): {e}", status=502)

    # Filtra las cabeceras de respuesta y corrige redirecciones internas si las hay
    response_headers = []
    for name, value in resp.raw.headers.items():
        if name.lower() in EXCLUDED_HEADERS:
            continue
        if name.lower() == "location":
            value = value.replace(TARGET_URL, f"https://{request.host}")
        response_headers.append((name, value))

    return Response(resp.content, status=resp.status_code, headers=response_headers)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
