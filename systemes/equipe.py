# systemes/equipe.py - KITTRA GARDIEN - Employé 1
# Fonctions: duel, calcul_force, get_equipe
# Règle: Ecart >= 2, sinon NE JOUE PAS
EQUIPES_FORCE = {
 "PSG": 95, "Real Madrid": 94, "Man City": 93, "Bayern Munich": 94, "Barcelone": 91,
 "Arsenal": 90, "Inter Milan": 89, "Liverpool": 92, "Dortmund": 86, "Porto": 84,
 "ASEC Mimosas": 62, "Racing d'Abidjan": 55, "Stade d'Abidjan": 52, "Le Havre": 58,
 "Clermont": 50, "Lorient": 56, "Etoile du Sahel": 60, "TP Mazembe": 64,
 "Stade Rennais": 68, "Montpellier": 54,
}
def get_equipe(nom):
    n = nom.strip()
    for k,v in EQUIPES_FORCE.items():
        if k.lower() in n.lower() or n.lower() in k.lower():
            return {"nom": k, "force": v, "niveau": "PRO" if v>=80 else "FAIBLE"}
    return {"nom": n, "force": 60, "niveau": "INCONNU"}

def calcul_force(A, B):
    ea = get_equipe(A); eb = get_equipe(B)
    ecart = ea["force"] - eb["force"]
    return {"A": ea, "B": eb, "ecart": ecart, "domicile_bonus": 3}

def duel(A, B):
    c = calcul_force(A,B)
    ecart = c["ecart"] + 3  # bonus domicile
    if ecart >= 2:
        verdict = f"✅ JOUE - {A} plus fort de {ecart}. V1 probable. MT-Fin probable: V1/V1 ou X/V1."
    elif ecart <= -2:
        verdict = f"✅ JOUE - {B} plus fort. V2 probable. MT-Fin probable: V2/V2 ou X/V2."
    else:
        verdict = f"⛔ NE JOUE PAS - Ecart {ecart} < 2. Trop serré. X/X ou V1/X possible."
    return f"⚔️ DUEL {A} ({c['A']['force']}) vs {B} ({c['B']['force']}) - Ecart: {ecart}\n{verdict}\nRègle: Ecart >=2 sinon NE JOUE PAS."
