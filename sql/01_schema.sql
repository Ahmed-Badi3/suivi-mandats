-- Schema du projet « Suivi de mandats ».
-- Les taux et ratios sont stockes en decimal : 0.0030 = 0,30 %.

-- Carte d'identite de chaque OPCVM
CREATE TABLE IF NOT EXISTS fonds (
    fonds_id       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code_isin      VARCHAR(12) NOT NULL UNIQUE,
    nom            TEXT NOT NULL,
    societe_gestion TEXT NOT NULL,
    categorie      TEXT NOT NULL CHECK (categorie IN ('obligataire', 'monetaire'))
);

-- Mandat fictif : une ligne par fonds
CREATE TABLE IF NOT EXISTS mandat (
    fonds_id                  INTEGER PRIMARY KEY REFERENCES fonds (fonds_id),
    benchmark_id              TEXT NOT NULL,
    objectif_surperformance   NUMERIC(8,6) NOT NULL,
    duration_min              NUMERIC(5,2) NOT NULL,
    duration_max              NUMERIC(5,2) NOT NULL,
    tracking_error_max        NUMERIC(8,6) NOT NULL,
    limite_emetteur           NUMERIC(8,6) NOT NULL,
    commission_fixe           NUMERIC(8,6) NOT NULL,
    taux_commission_variable  NUMERIC(8,6) NOT NULL,
    CHECK (duration_min <= duration_max)
);

-- Valeurs liquidatives et actif net (en MAD)
CREATE TABLE IF NOT EXISTS vl_fonds (
    fonds_id           INTEGER NOT NULL REFERENCES fonds (fonds_id),
    date_valeur        DATE NOT NULL,
    valeur_liquidative NUMERIC(18,6) NOT NULL CHECK (valeur_liquidative > 0),
    actif_net          NUMERIC(20,2) CHECK (actif_net >= 0),
    PRIMARY KEY (fonds_id, date_valeur)
);

-- Niveaux des indices de reference
CREATE TABLE IF NOT EXISTS indice_benchmark (
    benchmark_id TEXT NOT NULL,
    date_valeur  DATE NOT NULL,
    valeur       NUMERIC(18,6) NOT NULL CHECK (valeur > 0),
    PRIMARY KEY (benchmark_id, date_valeur)
);

-- Courbe des taux : un taux par date et par maturite
CREATE TABLE IF NOT EXISTS courbe_taux (
    date_courbe    DATE NOT NULL,
    maturite_jours INTEGER NOT NULL CHECK (maturite_jours > 0),
    taux           NUMERIC(10,6) NOT NULL,
    PRIMARY KEY (date_courbe, maturite_jours)
);
