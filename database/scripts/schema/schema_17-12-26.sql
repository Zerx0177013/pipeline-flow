SET client_encoding = 'UTF8';

SELECT 'CREATE DATABASE pipeline_dedup ENCODING ''UTF8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'pipeline_dedup')
\gexec

\c pipeline_dedup

CREATE SCHEMA IF NOT EXISTS traitement;

CREATE TABLE IF NOT EXISTS traitement.pretraitement (
  id               SERIAL PRIMARY KEY,
  id_original      INTEGER      NOT NULL,
  source           CHAR(1)      NOT NULL CHECK (source IN ('P', 'M', 'E')),
  nom_complet      VARCHAR(255),
  type_fournisseur VARCHAR(20),
  date_naissance   DATE,
  lieu_naissance   VARCHAR(100),
  genre            CHAR(1)      CHECK (genre IN ('M', 'F')),
  cin              VARCHAR(12),
  nif              VARCHAR(10),
  stat             VARCHAR(17),
  telephone        VARCHAR(20),

  CONSTRAINT uq_pretraitement_source UNIQUE (source, id_original)
);
