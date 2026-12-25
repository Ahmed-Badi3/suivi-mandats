-- Vues pour Power BI : des tables pretes a afficher, avec le nom des fonds.
-- Les indicateurs sont deja calcules par Python ; Power BI ne fait qu'afficher.

-- Performance par annee, en lien avec l'objectif du mandat
CREATE OR REPLACE VIEW vue_performance_annuelle AS
SELECT f.nom AS fonds, f.categorie, p.periode AS annee,
       p.rendement_fonds, p.rendement_benchmark, p.exces,
       m.objectif_surperformance,
       CASE WHEN p.exces >= m.objectif_surperformance THEN 'atteint' ELSE 'non atteint' END AS objectif
FROM performance p
JOIN fonds f USING (fonds_id)
JOIN mandat m USING (fonds_id)
WHERE p.type_periode = 'annee';

-- Courbes d'evolution, base 100 au depart, pour le fonds et sa reference
CREATE OR REPLACE VIEW vue_evolution AS
SELECT f.nom AS fonds, v.date_valeur,
       100 * v.valeur_liquidative
           / first_value(v.valeur_liquidative) OVER (PARTITION BY v.fonds_id ORDER BY v.date_valeur) AS fonds_base_100,
       i.valeur AS benchmark_base_100
FROM vl_fonds v
JOIN fonds f USING (fonds_id)
JOIN mandat m USING (fonds_id)
JOIN indice_benchmark i ON i.benchmark_id = m.benchmark_id AND i.date_valeur = v.date_valeur;

-- Alertes avec le nom des fonds
CREATE OR REPLACE VIEW vue_alertes AS
SELECT f.nom AS fonds, a.date_alerte, a.type_limite, a.valeur_observee, a.limite, a.statut
FROM alertes a
JOIN fonds f USING (fonds_id);

-- Liste des fonds : sert de filtre commun a toutes les vues dans Power BI
CREATE OR REPLACE VIEW vue_fonds AS
SELECT nom AS fonds, categorie, societe_gestion FROM fonds;
