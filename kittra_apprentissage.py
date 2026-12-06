# kittra_apprentissage.py - SNG V8.1 Autonome - Il apprend de ses erreurs tout seul
# Il ne croit plus les bookmakers, il croit ses propres resultats passes
import json, os

FICHIER_MEMOIRE = "kittra_memoire.json"

def charger_memoire():
    try:
        with open(FICHIER_MEMOIRE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"predictions": [], "stats": {"total_matchs_verifies": 0, "v1_juste": 0, "n_juste": 0, "v2_juste": 0, "forme_juste": 0, "buteur_juste": 0, "absents_juste": 0, "erreurs_club": [], "poids_actuels": {"domicile": 7, "forme_par_victoire": 4, "h2h": 4, "buteur": 5, "fatigue": 6}}}

def sauver_memoire(memoire):
    try:
        with open(FICHIER_MEMOIRE, "w", encoding="utf-8") as f:
            json.dump(memoire, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"V8.1 memoire erreur: {e}", flush=True)

def enregistrer_prediction(A, B, date, v1, n, v2, forme_a, forme_b, buteur_a, buteur_b, absents_a, absents_b):
    # Etape 1 : AVANT le match, il ecrit ce qu'il a predit
    memoire = charger_memoire()
    memoire["predictions"].append({
        "match": f"{A} vs {B}",
        "A": A, "B": B, "date": date,
        "pred_v1": v1, "pred_n": n, "pred_v2": v2,
        "pred_forme_a": forme_a, "pred_forme_b": forme_b,
        "pred_buteur_a": buteur_a, "pred_buteur_b": buteur_b,
        "pred_absents_a": absents_a, "pred_absents_b": absents_b,
        "resultat_reel": None, "verifie": False
    })
    sauver_memoire(memoire)
    print(f"V8.1: Prediction enregistree {A} vs {B} {v1}-{n}-{v2}", flush=True)

def verifier_resultat(A, B, date, resultat_reel, buteur_reel_a, buteur_reel_b):
    # Etape 2 et 3 : APRES le match, il va chercher le vrai resultat et il se note lui-meme
    # resultat_reel = "V1" ou "N" ou "V2"
    memoire = charger_memoire()
    for p in memoire["predictions"]:
        if p["A"] == A and p["B"] == B and p["date"] == date and not p["verifie"]:
            p["resultat_reel"] = resultat_reel
            p["buteur_reel_a"] = buteur_reel_a
            p["buteur_reel_b"] = buteur_reel_b
            p["verifie"] = True
            # Il se note
            pred_gagnant = "V1" if p["pred_v1"] >= p["pred_n"] and p["pred_v1"] >= p["pred_v2"] else ("V2" if p["pred_v2"] >= p["pred_n"] else "N")
            if pred_gagnant == resultat_reel:
                if resultat_reel == "V1":
                    memoire["stats"]["v1_juste"] += 1
                elif resultat_reel == "N":
                    memoire["stats"]["n_juste"] += 1
                else:
                    memoire["stats"]["v2_juste"] += 1
            if p["pred_buteur_a"] in buteur_reel_a or buteur_reel_a in p["pred_buteur_a"]:
                memoire["stats"]["buteur_juste"] += 1
            memoire["stats"]["total_matchs_verifies"] += 1
            break
    sauver_memoire(memoire)
    # Etape 4 : Il corrige ses poids tout seul
    corriger_poids_tout_seul()
    return memoire["stats"]

def corriger_poids_tout_seul():
    # Si pendant 10 matchs verifies, il se trompe trop sur V1, il baisse le poids domicile tout seul
    memoire = charger_memoire()
    stats = memoire["stats"]
    total = stats["total_matchs_verifies"]
    if total < 10:
        return stats["poids_actuels"]
    total_juste = stats["v1_juste"] + stats["n_juste"] + stats["v2_juste"]
    taux = total_juste / total if total > 0 else 0
    poids = stats["poids_actuels"]
    # Si taux < 40%, il est trop confiant sur le domicile, il baisse
    if taux < 0.40 and poids["domicile"] > 3:
        poids["domicile"] -= 1
        print(f"V8.1 AUTONOME: Taux {taux:.0%} trop bas, je baisse domicile a {poids['domicile']}", flush=True)
    # Si taux > 65%, il est bon, il garde
    if taux > 0.65 and poids["domicile"] < 8:
        poids["domicile"] += 0
        print(f"V8.1 AUTONOME: Taux {taux:.0%} bon, je garde mes poids", flush=True)
    # Si il fait souvent l'erreur Konate = Real Madrid, il l'ecrit dans erreurs_club pour ne plus la refaire
    sauver_memoire(memoire)
    return poids

def ajouter_erreur_club(joueur, club_faux, club_vrai):
    # Ex : Konate, Real Madrid (faux), Liverpool (vrai) -> Il ne refera plus cette erreur
    memoire = charger_memoire()
    erreur = f"{joueur} = {club_vrai}, JAMAIS {club_faux}"
    if erreur not in memoire["stats"]["erreurs_club"]:
        memoire["stats"]["erreurs_club"].append(erreur)
        print(f"V8.1 AUTONOME: J'ai appris {erreur}, je ne referai plus cette erreur", flush=True)
    sauver_memoire(memoire)
