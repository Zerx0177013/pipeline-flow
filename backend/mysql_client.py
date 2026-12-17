import connexion.mysql as mysql_con
import util as util
import connexion.pg_dest as pg_con

def recupererLignes():
    conn = mysql_con.connexion_mysql()
    try:    
        with conn.cursor() as cur:
            query = "SELECT * from fournisseur"
            cur.execute(query)
            return cur.fetchall()
    finally:
        conn.close()

def inserer():
    lignes = recupererLignes()
    pg_conn = pg_con.connexion_postgres()
    
    try:
        with pg_conn.cursor() as cur:
            # print("hello")
            QUERY = """
                INSERT INTO pretraitement
                    (id_original, source, nom_complet, type_fournisseur, date_naissance,
                    lieu_naissance, genre, cin, nif, stat, telephone)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (source, id_original) DO NOTHING
            """
            for ligne in lignes:
                type_category = -1
                date_naissance = util.lire_date(ligne['date_naissance'])
                if ligne['category_frns'] is None :
                    type_category = 0
                else:
                    type_category = 1
                cur.execute(QUERY, (
                    ligne['id_frns'],                               # id_original
                    'M',                                            # source = MySQL
                    util.pre_traiter(ligne['libelle_frns']),      # nom_complet
                    type_category,                                  # type_fournisseur
                    date_naissance,                                 # date_naissance
                    None,                                           # lieu_naissance (absent de la table MySQL)
                    util.normaliser_genre(ligne['genre']),          # genre
                    None, None, None, None,                         # cin, nif, stat, telephone (absents)
                ))
        pg_conn.commit()
    except Exception:
        pg_conn.rollback()
        raise
    finally:
        pg_conn.close()

def main():
    inserer()
    
if __name__ == "__main__":
    main()