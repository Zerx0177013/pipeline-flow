import connexion.mysql as mysql_con
import backend.util as util

conn = mysql_con.connexion_mysql()

def recupererLignes():
    try:
        with conn.cursor() as cur:
            query = "SELECT * from fournisseur"
            cur.execute(query)
            return cur.fetchall()
    finally:
        conn.close()

def pre_traiter():
    lignes = recupererLignes()
    for ligne in lignes:
        print(util.nettoyer_tout(ligne['libelle_frns']))

def main():
    pre_traiter()
    
if __name__ == "__main__":
    main()