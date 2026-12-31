"""Create missing demo records through the public API. Never truncate existing data."""
import json
from urllib.request import Request, urlopen

def api(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = Request("http://storefront/api/v1/" + path, data, {"Content-Type": "application/json"})
    with urlopen(req, timeout=15) as response:
        if body is None:
            return json.load(response)
        # Both create endpoints return a plain-text acknowledgement.
        if response.status != 201:
            raise RuntimeError(f"POST {path}: expected 201, got {response.status}")

email = "demo@atelier.test"
if not any(u["email"] == email for u in api("users")):
    api("users", dict(firstName="Bassem", lastName="Demo", email=email, phone="22000001"))
catalog = [
    ("Halo 01", "Audio", 299, "Casque sans fil à coussinets souples, finition graphite."),
    ("Arc Mini", "Bureau", 89, "Souris compacte et silencieuse pour le travail quotidien."),
    ("Studio 75", "Bureau", 239, "Clavier mécanique compact à touches contrastées."),
    ("Pulse S", "Audio", 159, "Enceinte portable au format compact avec double haut-parleur."),
    ("Frame 27", "Écran", 649, "Écran 27 pouces à pied réglable pour votre bureau."),
    ("Orbit", "Mobile", 189, "Montre connectée à écran carré et bracelet souple."),
]
existing = {p["name"] for p in api("products")}
for name, category, price, description in catalog:
    if name not in existing:
        api("products", dict(name=name, category=category, price=price,
                             stockQuantity=10000, description=description))
products = api("products")
missing = {row[0] for row in catalog} - {p["name"] for p in products}
if missing:
    raise RuntimeError(f"Missing demo products: {sorted(missing)}")
if not any(u["email"] == email for u in api("users")):
    raise RuntimeError("Demo customer missing")
print("Demo customer ready. Product count:", len(products))
