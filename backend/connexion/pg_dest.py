import os
import psycopg
from psycopg.rows import dict_row

def connexion_postgres():
    return psycopg.connect(
        host=os.getenv("PG_HOST", "localhost"),
        port=int(os.getenv("PG_PORT", 5432)),
        user=os.getenv("PG_USER", "postgres"),
        password=os.getenv("PG_PASSWORD", "postgres"),
        dbname=os.getenv("PG_DATABASE", "pipeline_dedup"),
        # les tables du pipeline sont dans le schéma "traitement"
        options="-c search_path=" + os.getenv("PG_SCHEMA", "traitement") + ",public",
        row_factory=dict_row,
    )