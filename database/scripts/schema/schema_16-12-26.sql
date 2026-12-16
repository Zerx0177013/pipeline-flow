CREATE TABLE IF NOT EXISTS pretraitement (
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
