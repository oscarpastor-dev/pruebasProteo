import os
from flask import Flask, redirect, request

app = Flask(__name__)

# URL de destino por defecto (puedes sobreescribirla en Azure App Settings)
TARGET_URL = os.environ.get("TARGET_URL", "https://mn50v57n-8000.brs.devtunnels.ms").rstrip("/")

# Catch-all: atrapa cualquier ruta y cualquier método HTTP
@app.route("/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
@app.route("/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
def redirect_all(path):
    # Reconstruye la URL destino manteniendo la ruta y los parámetros
    target = f"{TARGET_URL}/{path}"
    
    if request.query_string:
        target += f"?{request.query_string.decode('utf-8')}"
        
    # 302 es ideal para DevTunnels porque la URL puede cambiar
    return redirect(target, code=302)

# Endpoint oculto solo para que Azure sepa que la app está viva (Health Check)
@app.route("/_health")
def health():
    return "OK", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)