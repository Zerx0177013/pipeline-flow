import unicodedata

A_ENLEVER = " _-"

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