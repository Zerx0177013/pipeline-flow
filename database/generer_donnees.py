#!/usr/bin/env python3
"""Génère des données fictives (malgaches) avec des doublons « sales » pour tester un pipeline de dédoublonnage.

Sorties dans ./sortie :
  mysql_fournisseur.sql     -> table `fournisseur`   (base MySQL pipeline_dedup)
  postgres_personne.sql     -> table `personne`      (base PostgreSQL)
  excel_contribuables.xlsx  -> feuille `contribuables`
  verite_terrain.csv        -> pour chaque ligne générée, l'entité réelle qu'elle représente
                               (sert à mesurer la qualité du dédoublonnage, ne pas charger dans les bases)

Les trois sources partagent le même vivier de personnes et de sociétés : on peut donc aussi
chercher des doublons d'une base à l'autre.

Aucune dépendance externe. Graine fixe : relancer le script redonne exactement les mêmes données.
"""
import csv
import datetime as dt
import random
import unicodedata
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

SEED = 42
rng = random.Random(SEED)
SORTIE = Path(__file__).resolve().parent / "sortie"

# ---------------------------------------------------------------- viviers de valeurs

NOMS = [
    "Rakotomanana", "Rakotoarisoa", "Randrianarisoa", "Razafindrakoto", "Andriamampianina",
    "Rasoanaivo", "Ravelonarivo", "Rabemananjara", "Randriamahefa", "Ratsimbazafy",
    "Rakotondrabe", "Andrianjafy", "Razanamparany", "Rafanomezantsoa", "Rajaonarison",
    "Ramanantsoa", "Rasolofonirina", "Randrianasolo", "Raharimanana", "Rabearivelo",
    "Andriamanalina", "Rakotovao", "Razafimahatratra", "Ranaivoson", "Rasoamanarivo",
    "Rabenandrasana", "Rakotozafy", "Andrianaivo", "Ralambomanana", "Randrianirina",
]
PRENOMS = {
    "Hery": "M", "Mamy": "M", "Haja": "M", "Tojo": "M", "Andry": "M", "Faly": "M",
    "Rindra": "M", "Sitraka": "M", "Toky": "M", "Njaka": "M", "Fenitra": "M", "Tahina": "M",
    "Jean Claude": "M", "Jean Paul": "M", "Hasina": "M", "Liva": "M",
    "Fanja": "F", "Lalaina": "F", "Tiana": "F", "Nirina": "F", "Voahirana": "F", "Mialy": "F",
    "Miora": "F", "Ny Aina": "F", "Volana": "F", "Hanitra": "F", "Marie Rose": "F",
    "Fara": "F", "Onja": "F", "Hanta": "F", "Noro": "F", "Zo": "F",
}
# ville -> (quartiers, code postal)
QUARTIERS = {
    "Antananarivo": ([
        "Tanjombato", "Ankorondrano", "Andraharo", "Ivandry", "Analakely", "Isoraka",
        "Ampefiloha", "Itaosy", "Ambohipo", "Behoririka", "Antanimena", "Ankadifotsy",
        "Ambanidia", "Andoharanofotsy", "Ambohimanarina", "Ivato", "Anosibe", "Mahamasina",
    ], "101"),
    "Toamasina": (["Ampasimazava", "Tanambao V", "Bazar Be", "Ankirihiry"], "501"),
    "Antsirabe": (["Antsenakely", "Mahazoarivo", "Ambohimena"], "110"),
    "Fianarantsoa": (["Tsianolondroa", "Ambalapaiso", "Antarandolo"], "301"),
    "Mahajanga": (["Mahabibo", "Tsaramandroso", "Mangarivotra"], "401"),
    "Toliara": (["Betania", "Sanfily", "Mahavatse"], "601"),
    "Antsiranana": (["Tanambao", "Scama", "Lazaret"], "201"),
}
VILLES_RESIDENCE = list(QUARTIERS)
POIDS_RESIDENCE = [60, 8, 8, 6, 6, 6, 6]
LIEUX_NAISSANCE = VILLES_RESIDENCE + ["Ambositra", "Moramanga", "Manakara", "Morondava", "Ambatondrazaka"]
POIDS_NAISSANCE = [40, 8, 8, 8, 6, 6, 5, 4, 4, 4, 3, 4]
# variantes réalistes des noms de ville (anciens noms coloniaux, abréviations, fautes)
VARIANTES_VILLE = {
    "Antananarivo": ["Tana", "Tananarive", "Antananarivo Renivohitra", "Antanarivo", "Antananrivo"],
    "Toamasina": ["Tamatave", "Toamasna", "Toamasina I"],
    "Mahajanga": ["Majunga", "Mahajnga", "Mahajanga I"],
    "Toliara": ["Tuléar", "Tulear", "Toliary"],
    "Antsiranana": ["Diego Suarez", "Diégo", "Antsiranan"],
    "Fianarantsoa": ["Fianar", "Fianarantsao"],
    "Antsirabe": ["Antsirabe I", "Antsirab", "Antsirabé"],
    "Ambositra": ["Ambositr", "Ambosytra"],
    "Moramanga": ["Moramnga", "Moramanga Ville"],
    "Manakara": ["Manakar", "Manakara Be"],
    "Morondava": ["Morondav", "Morandava"],
    "Ambatondrazaka": ["Ambatondrazak", "Ambatondrazka"],
}
RUES = ["Rainandriamampandry", "Ratsimilaho", "Rabezavana", "Andrianampoinimerina",
        "Pasteur", "du Commerce", "Ravoninahitriniarivo", "de l'Indépendance"]
ACTIVITES = ["Import Export", "Distribution", "Construction", "Transport", "Services",
             "Informatique", "Commerce Général", "BTP", "Agro", "Négoce", "Logistique", "Immobilier"]
MOTS = ["Madagascar", "Mada", "Vanille Sava", "Fanilo", "Tsara", "Soa", "Fitia", "Mahery",
        "Ravinala", "Zebu", "Lalana", "Fanantenana", "Tsingy", "Baobab", "Avotra", "Fifaliana"]
CODES_ACTIVITE = ["46101", "47111", "49410", "41201", "62010", "10711", "46900", "56101", "01131"]
CATEGORIES = ["SARL", "SARLU", "SAR"]
POIDS_CATEGORIES = [55, 30, 15]
OPERATEURS = ["032", "033", "034", "037", "038"]

# ---------------------------------------------------------------- bruit générique sur du texte


def change_casse(s):
    return rng.choice([s.upper(), s.lower(), s.title(), s.capitalize()])


def tronque(s):
    """Rakotomanana -> Rakotomanan : il manque la fin."""
    return s[:-rng.randint(1, 2)] if len(s) > 6 else s


def coquille(s):
    """Faute de frappe : inversion, oubli ou doublement d'une lettre."""
    idx = [i for i, c in enumerate(s) if c.isalpha()]
    if len(idx) < 4:
        return s
    i = rng.choice(idx[1:-1])
    op = rng.choice(["inverse", "oubli", "double"])
    if op == "inverse" and i + 1 < len(s) and s[i + 1].isalpha():
        return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    if op == "oubli":
        return s[:i] + s[i + 1:]
    return s[:i] + s[i] + s[i:]


def espaces(s):
    """Espaces en trop : devant, derrière ou doublés au milieu."""
    op = rng.choice(["debut", "fin", "milieu"])
    if op == "debut":
        return " " + s
    if op == "fin":
        return s + rng.choice([" ", "  "])
    mots = s.split(" ")
    if len(mots) < 2:
        return s + " "
    i = rng.randrange(1, len(mots))
    return " ".join(mots[:i]) + "  " + " ".join(mots[i:])


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def remplace(s, table):
    """Remplace un des motifs de `table` présents dans s par une de ses variantes."""
    cles = [k for k in table if k in s]
    if not cles:
        return s
    k = rng.choice(cles)
    nouveau = rng.choice(table[k])
    res = s.replace(k, nouveau, 1)
    return " ".join(res.split()) if nouveau.strip() == "" else res


def bruite(s, ops, n_max=2):
    """Applique entre 1 et n_max transformations choisies au hasard."""
    if s is None:
        return None
    for op in rng.sample(ops, k=min(len(ops), rng.randint(1, n_max))):
        s = op(s)
    return s

# ---------------------------------------------------------------- variantes par type de champ


ABREV_SOCIETE = {
    "Société": ["Societe", "Ste", "STE", "Sté", "Sté.", "Soc.", ""],
    "Entreprise": ["Ets", "Ent.", "Ese", ""],
    "Ets": ["Etablissement", "Établissements", "Ets.", "ETS", ""],
    "Import Export": ["Import-Export", "Imp. Exp.", "Import/Export", "Imp-Exp", "Import"],
    "Commerce Général": ["Commerce General", "Com. Gén.", "Commerce Gal", "Commerce"],
    "Transport": ["Transports", "Trans."],
    "Services": ["Service", "Serv."],
    "Distribution": ["Distrib", "Distributions"],
    "Construction": ["Constructions", "Const."],
    "Informatique": ["Info", "Informatiq"],
    "Logistique": ["Logistics", "Log."],
    "Négoce": ["Negoce", "Négoces"],
    "&": ["et", "and", "&amp;"],
    "Madagascar": ["Mada", "MDG"],
}
VARIANTES_CATEGORIE = {
    "SARL": ["sarl", "Sarl", "S.A.R.L", "S.A.R.L.", "SARL ", " SARL", "S.a.r.l"],
    "SARLU": ["sarlu", "Sarlu", "S.A.R.L.U", "SARL U", "SARL-U", "SARLU "],
    "SAR": ["sar", "Sar", "S.A.R", "SAR.", " SAR"],
}
VARIANTES_GENRE = {
    "M": ["m", "Masculin", "masculin", "H", "Homme", "homme", "Male", "M "],
    "F": ["f", "Féminin", "feminin", "Femme", "femme", "Female", " F"],
}
ABREV_ADRESSE = {
    "Lot ": ["lot ", "LOT ", "Lot. ", "L ", "Lt ", ""],
    " Bis": [" bis", " B", " BIS", "bis"],
    " Ter": [" ter", " T", " TER"],
    "Rue ": ["rue ", "R. ", "RUE "],
    ", ": [" ", " - ", ",", " , "],
    **{ville: variantes for ville, variantes in VARIANTES_VILLE.items()},
}


def var_categorie(c):
    return rng.choice(VARIANTES_CATEGORIE[c] + [None])


def var_genre(g):
    return rng.choice(VARIANTES_GENRE[g] + [None])


def var_nom(s):
    return bruite(s, [change_casse, tronque, coquille, espaces, sans_accents])


def var_prenom(s):
    def initiale(x):
        return x[0] + "."

    def colle(x):
        return x.replace(" ", rng.choice(["", "-"]))
    r = rng.random()
    if r < 0.08:
        return None
    ops = [change_casse, coquille, sans_accents, espaces, colle] + ([initiale] if r < 0.2 else [])
    return bruite(s, ops)


def var_societe(s, categorie=None):
    def ajoute_categorie(x):
        # ex. « Société Tanjombato » -> « Société Tanjombato SAR » (parfois la mauvaise catégorie)
        cat = categorie if categorie and rng.random() < 0.8 else rng.choice(CATEGORIES)
        return f"{x} {rng.choice([cat] + VARIANTES_CATEGORIE[cat])}".rstrip()
    ops = [change_casse, coquille, espaces, sans_accents, tronque, ajoute_categorie,
           lambda x: remplace(x, ABREV_SOCIETE), lambda x: remplace(x, ABREV_SOCIETE)]
    return bruite(s, ops, n_max=3)


def var_adresse(s):
    def sans_ville(x):
        return x.split(",")[0] if "," in x else x

    def ajoute_pays(x):
        return x + rng.choice([" Madagascar", ", Madagascar", " MADAGASCAR"])
    ops = [change_casse, espaces, sans_accents, coquille, sans_ville, ajoute_pays,
           lambda x: remplace(x, ABREV_ADRESSE), lambda x: remplace(x, ABREV_ADRESSE)]
    return bruite(s, ops, n_max=3)


def var_lieu(s):
    r = rng.random()
    if r < 0.1:
        return None
    if r < 0.55:
        return rng.choice(VARIANTES_VILLE[s])
    return bruite(s, [change_casse, espaces, sans_accents, tronque])


def var_date(d):
    r = rng.random()
    if r < 0.30:
        return None
    if r < 0.60 and d.day <= 12 and d.day != d.month:
        return d.replace(day=d.month, month=d.day)  # jour et mois inversés
    try:
        return d.replace(year=d.year + rng.choice([-1, 1]))  # année mal saisie
    except ValueError:  # 29 février
        return d


def groupe(chiffres, tailles, sep):
    morceaux, i = [], 0
    for t in tailles:
        morceaux.append(chiffres[i:i + t])
        i += t
    return sep.join(morceaux)


def var_nif(n):
    return rng.choice([
        groupe(n, [3, 3, 4], " "), groupe(n, [3, 3, 4], "-"), f"NIF {n}", f"NIF: {n}",
        n[:-1], f" {n}", None,
    ])


def var_stat(s):
    brut = s.replace(" ", "")
    return rng.choice([brut, s.replace(" ", "."), groupe(brut, [5, 2, 4, 6], " "),
                       f"STAT {s}", s + " ", None])


def var_cin(c):
    return rng.choice([groupe(c, [3, 3, 3, 3], " "), groupe(c, [3, 3, 3, 3], "."),
                       groupe(c, [3, 3, 3, 3], "-"), f"CIN {c}", c[:-1], None])


MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


def date_texte(d):
    """Format canonique d'une date dans Excel (texte, comme une saisie manuelle)."""
    return d.strftime("%d/%m/%Y") if isinstance(d, dt.date) else d


def var_date_texte(d):
    """Date Excel bruitée : autre format d'écriture, ou date elle-même erronée/absente."""
    if rng.random() < 0.4:
        return var_date(d)  # renvoie une date (formatée ensuite en jj/mm/aaaa) ou None
    return rng.choice([
        d.isoformat(), d.strftime("%d-%m-%Y"), d.strftime("%d/%m/%y"), d.strftime("%d.%m.%Y"),
        f"{d.day}/{d.month}/{d.year}", f"{d.day} {MOIS[d.month - 1]} {d.year}",
        f"{d.day:02d}/{d.month:02d}/{d.year} ",
    ])


def var_telephone(t):
    sans0 = t[1:]
    return rng.choice([
        f"+261 {groupe(sans0, [2, 2, 3, 2], ' ')}", f"+261{sans0}", f"261{sans0}",
        groupe(t, [3, 2, 3, 2], " "), groupe(t, [3, 2, 3, 2], "-"), groupe(t, [3, 2, 3, 2], "."),
        groupe(sans0, [2, 2, 3, 2], " "), None,
    ])

# ---------------------------------------------------------------- entités « vraies »


def date_aleatoire(annee_min, annee_max):
    debut, fin = dt.date(annee_min, 1, 1), dt.date(annee_max, 12, 31)
    return debut + dt.timedelta(days=rng.randrange((fin - debut).days))


def numero_unique(deja, generateur):
    while True:
        n = generateur()
        if n not in deja:
            deja.add(n)
            return n


def chiffres(k):
    return "".join(rng.choice("0123456789") for _ in range(k))


def adresse(ville):
    quartiers, cp = QUARTIERS[ville]
    q = rng.choice(quartiers)
    suffixe = rng.choices(["", " Bis", " Ter", " A"], weights=[60, 20, 12, 8])[0]
    n = rng.randint(1, 250)
    if rng.random() < 0.75:
        lot = rng.choice([
            f"{rng.choice(['I', 'II', 'III', 'IV', 'V', 'VI'])} {rng.choice('ABCDEFGHKMNPST')} {n}{suffixe}",
            f"{rng.choice(['I', 'II', 'III', 'IV', 'V'])}{rng.choice('ABCDEFGHKM')} {n}{suffixe}",
            f"{n}{suffixe}",
        ])
        return f"Lot {lot} {q}, {ville} {cp}"
    return f"Rue {rng.choice(RUES)} {n}{suffixe} {q}, {ville} {cp}"


uniques = {"cin": set(), "tel": set(), "nif": set(), "stat": set(), "societe": set()}


def creer_personne(i):
    prenom = rng.choice(list(PRENOMS))
    lieu = rng.choices(LIEUX_NAISSANCE, weights=POIDS_NAISSANCE)[0]
    ville = rng.choices(VILLES_RESIDENCE, weights=POIDS_RESIDENCE)[0]
    province = {"Antananarivo": "1", "Antsirabe": "1", "Fianarantsoa": "2", "Toamasina": "3",
                "Mahajanga": "4", "Toliara": "5", "Antsiranana": "7"}.get(lieu, rng.choice("123456"))
    return {
        "id": f"P{i:04d}", "nom": rng.choice(NOMS), "prenom": prenom, "genre": PRENOMS[prenom],
        "date_naissance": date_aleatoire(1955, 2003), "lieu_naissance": lieu,
        "adresse": adresse(ville),
        "cin": numero_unique(uniques["cin"], lambda: province + chiffres(11)),
        "telephone": numero_unique(uniques["tel"], lambda: rng.choice(OPERATEURS) + chiffres(7)),
    }


def nom_societe(proprio):
    forme = rng.random()
    if forme < 0.30:
        q = rng.choice(QUARTIERS["Antananarivo"][0])
        return f"Société {q}" if rng.random() < 0.5 else f"Société {q} {rng.choice(ACTIVITES)}"
    if forme < 0.55:
        return f"{proprio['nom']} {rng.choice(ACTIVITES)}"
    if forme < 0.68:
        return f"Ets {proprio['nom']} & Fils"
    if forme < 0.84:
        return f"Entreprise {proprio['prenom']} {rng.choice(ACTIVITES)}"
    return f"{rng.choice(MOTS)} {rng.choice(ACTIVITES)}"


def stat():
    return f"{rng.choice(CODES_ACTIVITE)} 11 {rng.randint(2000, 2024)} 0 {chiffres(5)}"


def creer_societe(i, proprio):
    return {
        "id": f"S{i:04d}", "nom": numero_unique(uniques["societe"], lambda: nom_societe(proprio)),
        "categorie": rng.choices(CATEGORIES, weights=POIDS_CATEGORIES)[0],
        "adresse": adresse(rng.choices(VILLES_RESIDENCE, weights=POIDS_RESIDENCE)[0]),
        "nif": numero_unique(uniques["nif"], lambda: "400" + chiffres(7)),
        "stat": numero_unique(uniques["stat"], stat),
        "proprio": proprio,
    }

# ---------------------------------------------------------------- copies bruitées


def nb_copies():
    return rng.choices([1, 2, 3, 4], weights=[52, 26, 14, 8])[0]


def avec_doublons(canon, bruiteurs, p_champ=0.45):
    """Renvoie la ligne canonique + ses doublons bruités.

    bruiteurs : {champ: fonction(valeur) -> valeur bruitée}
    Chaque champ d'un doublon est bruité avec la probabilité p_champ ; au moins un champ l'est,
    sauf dans ~10 % des cas où l'on garde un doublon strictement identique.
    """
    def copie_bruitee():
        ligne = dict(canon)
        touches = [c for c in bruiteurs if rng.random() < p_champ]
        if not touches and rng.random() > 0.10:
            touches = [rng.choice(list(bruiteurs))]
        for c in touches:
            ligne[c] = bruiteurs[c](ligne[c])
        return ligne
    n = nb_copies()
    premiere = copie_bruitee() if rng.random() < 0.15 else dict(canon)
    return [premiere] + [copie_bruitee() for _ in range(n - 1)]

# ---------------------------------------------------------------- écriture des fichiers


def sql_val(v):
    if v is None:
        return "NULL"
    if isinstance(v, dt.date):
        return f"'{v.isoformat()}'"
    if isinstance(v, int):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def inserts(table, colonnes, lignes):
    valeurs = ",\n".join("(" + ", ".join(sql_val(l[c]) for c in colonnes) + ")" for l in lignes)
    return f"INSERT INTO {table} ({', '.join(colonnes)}) VALUES\n{valeurs};\n"


def col_lettre(i):
    s, i = "", i + 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def ecrire_xlsx(chemin, feuille, entetes, lignes, largeurs):
    """Écrit un .xlsx minimal (texte uniquement, en-tête en gras et figé) sans dépendance."""
    def cellule(ref, val, style=0):
        if val is None:
            return ""
        attr_style = f' s="{style}"' if style else ""
        return (f'<c r="{ref}" t="inlineStr"{attr_style}><is>'
                f'<t xml:space="preserve">{escape(str(val))}</t></is></c>')

    rangs = ['<row r="1">' + "".join(cellule(f"{col_lettre(j)}1", h, 1) for j, h in enumerate(entetes)) + "</row>"]
    for i, ligne in enumerate(lignes, start=2):
        rangs.append(f'<row r="{i}">' + "".join(cellule(f"{col_lettre(j)}{i}", v) for j, v in enumerate(ligne)) + "</row>")
    cols = "".join(f'<col min="{j + 1}" max="{j + 1}" width="{w}" customWidth="1"/>' for j, w in enumerate(largeurs))
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    ns_r = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    entete_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    fichiers = {
        "[Content_Types].xml": entete_xml +
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            '</Types>',
        "_rels/.rels": entete_xml +
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        "xl/workbook.xml": entete_xml +
            f'<workbook {ns} {ns_r}><sheets><sheet name="{escape(feuille)}" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": entete_xml +
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            '</Relationships>',
        "xl/styles.xml": entete_xml +
            f'<styleSheet {ns}>'
            '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
            '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>'
            '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
            '</styleSheet>',
        "xl/worksheets/sheet1.xml": entete_xml +
            f'<worksheet {ns}><sheetViews><sheetView workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            f'<cols>{cols}</cols><sheetData>{"".join(rangs)}</sheetData></worksheet>',
    }
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        for nom, contenu in fichiers.items():
            z.writestr(nom, contenu)

# ---------------------------------------------------------------- génération des trois bases


def main():
    SORTIE.mkdir(exist_ok=True)
    personnes = [creer_personne(i) for i in range(1, 321)]
    proprios = personnes[:150]          # les 150 premières personnes dirigent une société
    independants = personnes[150:]      # les autres : particuliers / entrepreneurs individuels
    societes = [creer_societe(i, p) for i, p in enumerate(proprios, start=1)]
    societe_de = {s["proprio"]["id"]: s for s in societes}
    verite = []  # (base, id_ligne, id_entite)

    # --- MySQL : fournisseur (date de naissance et genre = ceux du gérant)
    lignes = []
    for s in rng.sample(societes, 120):
        canon = {"_entite": s["id"], "libelle_frns": s["nom"], "address_frns": s["adresse"],
                 "category_frns": s["categorie"], "date_naissance": s["proprio"]["date_naissance"],
                 "genre": s["proprio"]["genre"]}
        lignes += avec_doublons(canon, {
            "libelle_frns": lambda v, c=s["categorie"]: var_societe(v, c),
            "address_frns": var_adresse, "category_frns": var_categorie,
            "date_naissance": var_date, "genre": var_genre,
        })
    rng.shuffle(lignes)
    for i, l in enumerate(lignes, start=1):
        l["id_frns"] = i
        verite.append(("mysql.fournisseur", i, l["_entite"]))
    cols = ["id_frns", "libelle_frns", "address_frns", "category_frns", "date_naissance", "genre"]
    (SORTIE / "mysql_fournisseur.sql").write_text(
        "-- Données fictives avec doublons volontaires (générées par generer_donnees.py)\n"
        "CREATE DATABASE IF NOT EXISTS pipeline_dedup CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\n"
        "USE pipeline_dedup;\n\n"
        "DROP TABLE IF EXISTS fournisseur;\n"
        "CREATE TABLE fournisseur (\n"
        "  id_frns        INT AUTO_INCREMENT PRIMARY KEY,\n"
        "  libelle_frns   VARCHAR(150),\n"
        "  address_frns   VARCHAR(255),\n"
        "  category_frns  VARCHAR(20),  -- VARCHAR et non ENUM : on garde les variantes sales (sarl, S.A.R.L...)\n"
        "  date_naissance DATE,\n"
        "  genre          VARCHAR(10)\n"
        ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;\n\n"
        "SET NAMES utf8mb4;\n" + inserts("fournisseur", cols, lignes), encoding="utf-8")
    stats = [("MySQL fournisseur", len(lignes), 120)]

    # --- PostgreSQL : personne
    lignes = []
    for p in rng.sample(personnes, 150):
        if p["id"] in societe_de:
            societe, cat = societe_de[p["id"]]["nom"], societe_de[p["id"]]["categorie"]
        elif rng.random() < 0.5:  # salarié d'une société
            s = rng.choice(societes)
            societe, cat = s["nom"], s["categorie"]
        else:
            societe, cat = None, None
        canon = {"_entite": p["id"], "nom": p["nom"], "prenom": p["prenom"], "cin": p["cin"],
                 "societe": societe, "date_naissance": p["date_naissance"],
                 "lieu_naissance": p["lieu_naissance"], "address": p["adresse"]}
        copies = avec_doublons(canon, {
            "nom": var_nom, "prenom": var_prenom, "cin": var_cin,
            "societe": lambda v, c=cat: var_societe(v, c) if v else v,
            "date_naissance": var_date, "lieu_naissance": var_lieu, "address": var_adresse,
        })
        for l in copies[1:]:
            r = rng.random()
            if r < 0.08 and l["prenom"]:      # nom et prénom inversés
                l["nom"], l["prenom"] = l["prenom"], l["nom"]
            elif r < 0.14:                    # nom complet dans `nom`, prénom vide
                l["nom"], l["prenom"] = f"{l['nom']} {p['prenom']}".strip(), None
        lignes += copies
    rng.shuffle(lignes)
    for i, l in enumerate(lignes, start=1):
        l["id"] = i
        verite.append(("postgres.personne", i, l["_entite"]))
    cols = ["id", "nom", "prenom", "cin", "societe", "date_naissance", "lieu_naissance", "address"]
    (SORTIE / "postgres_personne.sql").write_text(
        "-- Données fictives avec doublons volontaires (générées par generer_donnees.py)\n"
        "SET client_encoding = 'UTF8';\n\n"
        "DROP TABLE IF EXISTS personne;\n"
        "CREATE TABLE personne (\n"
        "  id             SERIAL PRIMARY KEY,\n"
        "  nom            VARCHAR(120),\n"
        "  prenom         VARCHAR(100),\n"
        "  cin            VARCHAR(20),  -- texte : variantes avec espaces, points, tirets, préfixe « CIN »\n"
        "  societe        VARCHAR(150),\n"
        "  date_naissance DATE,\n"
        "  lieu_naissance VARCHAR(100),\n"
        "  address        VARCHAR(255)\n"
        ");\n\n" + inserts("personne", cols, lignes) +
        "\nSELECT setval('personne_id_seq', (SELECT MAX(id) FROM personne));\n", encoding="utf-8")
    stats.append(("PostgreSQL personne", len(lignes), 150))

    # --- Excel : contribuables (sociétés + entrepreneurs individuels)
    def libelle_personne(p):
        return f"{p['nom'].upper()} {p['prenom']}"

    def var_libelle_personne(v):
        nom, _, prenom = v.partition(" ")
        r = rng.random()
        if r < 0.25:
            return f"{prenom} {nom}"                       # ordre inversé
        if r < 0.40:
            return f"{nom} {prenom[0]}."                   # prénom en initiale
        return bruite(v, [change_casse, tronque, coquille, espaces, sans_accents])

    lignes = []
    entites = [("s", s) for s in rng.sample(societes, 85)] + [("p", p) for p in rng.sample(independants, 55)]
    for genre_entite, e in entites:
        if genre_entite == "s":
            canon = {"_entite": e["id"], "nif": e["nif"], "stat": e["stat"], "cin": e["proprio"]["cin"],
                     "libelle": e["nom"], "date_naissance": e["proprio"]["date_naissance"],
                     "telephone": e["proprio"]["telephone"]}
            var_lib = lambda v, c=e["categorie"]: var_societe(v, c)
        else:
            canon = {"_entite": e["id"], "nif": numero_unique(uniques["nif"], lambda: "400" + chiffres(7)),
                     "stat": numero_unique(uniques["stat"], stat), "cin": e["cin"],
                     "libelle": libelle_personne(e), "date_naissance": e["date_naissance"],
                     "telephone": e["telephone"]}
            var_lib = var_libelle_personne
        lignes += avec_doublons(canon, {"nif": var_nif, "stat": var_stat, "cin": var_cin,
                                        "libelle": var_lib, "date_naissance": var_date_texte,
                                        "telephone": var_telephone})
    rng.shuffle(lignes)
    for l in lignes:
        l["date_naissance"] = date_texte(l["date_naissance"])
    cols = ["nif", "stat", "cin", "libelle", "date_naissance", "telephone"]
    for i, l in enumerate(lignes, start=2):  # ligne 1 = en-tête
        verite.append(("excel.contribuables", i, l["_entite"]))
    ecrire_xlsx(SORTIE / "excel_contribuables.xlsx", "contribuables", cols,
                [[l[c] for c in cols] for l in lignes], [16, 26, 20, 42, 16, 20])
    stats.append(("Excel contribuables", len(lignes), len(entites)))

    with open(SORTIE / "verite_terrain.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["base", "id_ligne", "id_entite"])
        w.writerows(verite)

    for nom, n_lignes, n_entites in stats:
        print(f"{nom:22} {n_lignes:4} lignes pour {n_entites:3} entités réelles "
              f"-> {n_lignes - n_entites} doublons")
    print(f"Fichiers écrits dans {SORTIE}")


if __name__ == "__main__":
    main()
