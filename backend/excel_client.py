import re
from pathlib import Path

from openpyxl import load_workbook

import util as util
import connexion.pg_dest as pg_con

CHEMIN_EXCEL = Path(__file__).resolve().parent.parent / "database" / "scripts" / "seed" / "excel_contribuables.xlsx"
FEUILLE = "contribuables"


def garder_chiffres(valeur):
    """Garde uniquement les chiffres : 'NIF 4006163070' -> '4006163070', '37 58 804 34' -> '375880434'."""
    if valeur is None:
        return None
    chiffres = re.sub(r"\D", "", str(valeur))
    return chiffres or None


def recupererLignes():
    """Renvoie les lignes de la feuille sous forme de dictionnaires, avec 'num_ligne' = numéro de ligne Excel."""
    wb = load_workbook(CHEMIN_EXCEL, read_only=True, data_only=True)
    try:
        lignes = wb[FEUILLE].iter_rows(values_only=True)
        entetes = next(lignes)
        resultat = []
        # la 1re ligne est l'en-tête, les données commencent à la ligne 2
        for num_ligne, valeurs in enumerate(lignes, start=2):
            if all(v is None for v in valeurs):
                continue
            # zip s'arrête à la plus courte : une ligne sans téléphone n'a que 5 cases,
            # d'où les .get() plus bas
            ligne = dict(zip(entetes, valeurs))
            ligne['num_ligne'] = num_ligne
            resultat.append(ligne)
        return resultat
    finally:
        wb.close()


def inserer():
    lignes = recupererLignes()
    pg_conn = pg_con.connexion_postgres()
    try:
        with pg_conn.cursor() as cur:
            for ligne in lignes:
                cur.execute(util.QUERY, (
                    ligne['num_ligne'],                             # id_original (pas d'id dans l'Excel : numéro de ligne)
                    'E',                                            # source = Excel
                    util.pre_traiter(ligne.get('libelle')),         # nom_complet
                    None,                                           # type_fournisseur (pas de colonne pour le déduire)
                    util.lire_date(ligne.get('date_naissance')),    # date_naissance
                    None,                                           # lieu_naissance (absent)
                    None,                                           # genre (absent)
                    util.normaliser_cin(ligne.get('cin')),          # cin
                    garder_chiffres(ligne.get('nif')),              # nif
                    garder_chiffres(ligne.get('stat')),             # stat
                    garder_chiffres(ligne.get('telephone')),        # telephone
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
