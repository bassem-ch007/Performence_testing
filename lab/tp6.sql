-- Catalogue de test synthétique. Aucun accès aux tables de la boutique.
CREATE SCHEMA IF NOT EXISTS atelier_tp6;
CREATE TABLE IF NOT EXISTS atelier_tp6.produits (
    id integer PRIMARY KEY, nom text, categorie text, prix numeric(10,2)
);
CREATE TABLE IF NOT EXISTS atelier_tp6.consultations (
    produit_id integer REFERENCES atelier_tp6.produits(id),
    instant timestamptz DEFAULT clock_timestamp()
);
INSERT INTO atelier_tp6.produits
SELECT i, 'Article ' || i, (ARRAY['Audio','Bureau','Mobile','Écran'])[1+i%4],
       10 + (i*37 % 90000)/100.0
FROM generate_series(1,10000) AS g(i)
ON CONFLICT (id) DO NOTHING;
ANALYZE atelier_tp6.produits;
SELECT id FROM atelier_tp6.produits WHERE id BETWEEN 1 AND 10000 ORDER BY random();
