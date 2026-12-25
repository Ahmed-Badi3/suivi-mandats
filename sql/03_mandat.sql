-- Mandat FICTIF (projet pedagogique). Une ligne par fonds, valeurs modifiables.
-- benchmark_id : indice synthetique construit par src/calculs/benchmark.py.
INSERT INTO mandat (fonds_id, benchmark_id, objectif_surperformance, duration_min, duration_max,
                    tracking_error_max, limite_emetteur, commission_fixe, taux_commission_variable)
SELECT fonds_id,
       CASE code_isin
           WHEN 'MA0000040602' THEN 'SYNTH_5ANS'
           WHEN 'MA0000035917' THEN 'SYNTH_5ANS'
           WHEN 'MA0000042210' THEN 'SYNTH_5ANS'
           ELSE 'SYNTH_3MOIS'
       END,
       CASE categorie WHEN 'obligataire' THEN 0.0030 ELSE 0.0010 END,
       CASE categorie WHEN 'obligataire' THEN 3 ELSE 0 END,
       CASE categorie WHEN 'obligataire' THEN 6 ELSE 1 END,
       CASE categorie WHEN 'obligataire' THEN 0.015 ELSE 0.005 END,
       0.10, 0.0020, 0.15
FROM fonds
ON CONFLICT (fonds_id) DO NOTHING;
