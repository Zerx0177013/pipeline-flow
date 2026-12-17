import util as util
import connexion.pg as pg
import connexion.pg_dest as destination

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
    pg_dest = destination.connexion_postgres()
    try:
        with pg_dest.cursor() as cur:
            for ligne in lignes:
                # parties = [p for p in (ligne['nom'], ligne['prenom']) if p]
                parties = []
                for p in (ligne['nom'], ligne['prenom']):
                    if p:
                        parties.append(p)
                nom_complet = util.pre_traiter(" ".join(parties)) if parties else None
                if ligne['societe'] is None:
                    type_fournisseur = 0
                else:
                    type_fournisseur = 1
                cur.execute(util.QUERY,(
                    ligne['id'],                                    # id_original
                    'P',                                            # source = Postgres
                    nom_complet,                                    # nom_complet
                    type_fournisseur,                               # type_fournisseur
                    util.lire_date(ligne['date_naissance']),        # date_naissance
                    util.pre_traiter(ligne['lieu_naissance']),      # lieu_naissance
                    None,                                           # genre (absent de la table personne)
                    util.normaliser_cin(ligne['cin']),              # cin
                    None, None, None,                               # nif, stat, telephone (absents)
                ))
        pg_dest.commit()
    except Exception:
        pg_dest.rollback()
        raise
    finally:
        pg_dest.close()

def main():
    inserer()
    
if __name__ == "__main__":
    main()