import re
import unicodedata
from datetime import date, datetime

A_ENLEVER = " _-"

MOIS = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout",
        "septembre", "octobre", "novembre", "decembre"]

QUERY = """
                INSERT INTO pretraitement
                    (id_original, source, nom_complet, type_fournisseur, date_naissance,
                    lieu_naissance, genre, cin, nif, stat, telephone)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (source, id_original) DO NOTHING
        """

def normaliser_genre(valeur):
    if not valeur:
        return None
    v = valeur.strip().upper()
    if v in ('M', 'H', 'HOMME', 'MALE', 'MASCULIN'):
        return 'M'
    if v in ('F', 'FEMME', 'FEMALE', 'FEMININ', 'FÉMININ'):
        return 'F'
    return None    

def pre_traiter(texte):
    if texte is None:
        return None
    madio = nettoyer_tout(texte)
    return to_upper(madio)


def normaliser_cin(valeur):
    """Garde uniquement les chiffres du CIN : 'CIN 160.810.620-034' -> '160810620034'."""
    if valeur is None:
        return None
    chiffres = re.sub(r"\D", "", str(valeur))
    return chiffres or None


def to_upper(texte: str) -> str:
    return texte.upper()

def nettoyer_tout(texte: str) -> str:
    texte = enlever_accents(texte)
    for c in A_ENLEVER:
        texte = texte.replace(c, "")
    return texte

def enlever_accents(texte : str) -> str:
    decompose = unicodedata.normalize("NFD", texte)

    resultat = ""
    for c in decompose:
        if unicodedata.category(c) != "Mn":
            resultat += c
    return resultat

def lire_date(valeur) -> date | None:
    """Transforme une date dans n'importe quel format des sources en objet date.

    Formats acceptés : 1978-09-07, 07-09-1978, 07/09/1978, 07.09.1978, 7/9/1978,
    07/09/78, 7 septembre 1978, ainsi que les objets date/datetime (MySQL, Postgres).
    Renvoie None si la valeur est vide ou illisible.
    """
    if valeur is None:
        return None
    if isinstance(valeur, datetime):
        return valeur.date()
    if isinstance(valeur, date):
        return valeur

    texte = enlever_accents(str(valeur)).strip().lower()
    if texte == "":
        return None

    # aaaa-mm-jj (format ISO)
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", texte)
    if m:
        return creer_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    # jj-mm-aaaa, jj/mm/aaaa, jj.mm.aaaa, jj/mm/aa
    m = re.fullmatch(r"(\d{1,2})[-/. ](\d{1,2})[-/. ](\d{4}|\d{2})", texte)
    if m:
        return creer_date(annee_complete(m.group(3)), int(m.group(2)), int(m.group(1)))

    # 7 septembre 1978
    m = re.fullmatch(r"(\d{1,2}) ([a-z]+) (\d{4})", texte)
    if m and m.group(2) in MOIS:
        return creer_date(int(m.group(3)), MOIS.index(m.group(2)) + 1, int(m.group(1)))

    return None


def annee_complete(annee: str) -> int:
    """Complète une année sur 2 chiffres : 78 -> 1978, 03 -> 2003 (jamais dans le futur)."""
    if len(annee) == 4:
        return int(annee)
    annee_courante = date.today().year
    resultat = 2000 + int(annee)
    if resultat > annee_courante:
        resultat -= 100
    return resultat


def creer_date(annee: int, mois: int, jour: int) -> date | None:
    """Crée la date, ou renvoie None si elle n'existe pas (ex. 31/02)."""
    try:
        return date(annee, mois, jour)
    except ValueError:
        return None


def formater_date(d: date | None) -> str | None:
    """Affiche une date au format uniforme jj-mm-aaaa."""
    if d is None:
        return None
    return d.strftime("%d-%m-%Y")