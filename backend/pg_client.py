import util as util
import connexion.pg as pg

def recupererLignes():
    conn = pg.connexion_postgres()
    try:
        with conn.cursor() as cur:
            query = "SELECT * FROM personne"
            cur.execute(query);
            return cur.fetchall()
    finally:
        conn.close()
        
def inserer():
    lignes = recupererLignes()
    for ligne in lignes:
        print(ligne['id'], ligne['nom'], ligne['prenom'])

def main():
    inserer()
    
if __name__ == "__main__":
    main()