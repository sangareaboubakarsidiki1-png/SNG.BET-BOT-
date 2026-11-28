# systemes/equipe.py - VERSION FINALE COMPLETE - AVEC WEB SEUL SANS CLE
# ROLE : L'ANALYSTE - Il fait uniquement le duel, il ne fait pas de coupon
# REGLE : Ce fichier ne demarre JAMAIS seul. Il attend que main.py / kittra_cerveau.py l'appelle
# REGLE : Aucune cle directe. Seulement des donnees equipes + web gratuit sans cle. GitHub ne bloque pas.
# REGLE : 0 doublon, 0 fonction de test, 0 coupon. Une seule fonction duel.
# LOGIQUE 3 NIVEAUX :
# Niveau 1 : info de main.py avec API reelle (TheSportsDB + API-Football) si dispo
# Niveau 2 : web seul, sans cle, avec TheSportsDB gratuit - IDEE GARDIEN
# Niveau 3 : base fixe, 20 equipes, si API et web ne marchent pas

import urllib.request
import json

# ========== BASE 20 EQUIPES : 10 PROS + 10 FAIBLES - MEME QUE DANS LE CERVEAU ==========
EQUIPES = {
    "PSG": {"niveau": "PRO", "pays": "France", "force": 92, "attaque": 93, "defense": 88, "forme": "V-V-V-N-V", "buteur": "Dembele", "gardien": "Donnarumma", "domicile": 90, "exterieur": 85},
    "Real Madrid": {"niveau": "PRO", "pays": "Espagne", "force": 93, "attaque": 92, "defense": 89, "forme": "V-V-N-V-V", "buteur": "Mbappe", "gardien": "Courtois", "domicile": 91, "exterieur": 88},
    "Man City": {"niveau": "PRO", "pays": "Angleterre", "force": 92, "attaque": 91, "defense": 90, "forme": "V-V-V-V-N", "buteur": "Haaland", "gardien": "Ederson", "domicile": 92, "exterieur": 86},
    "Bayern Munich": {"niveau": "PRO", "pays": "Allemagne", "force": 94, "attaque": 95, "defense": 87, "forme": "V-V-V-V-V", "buteur": "Kane", "gardien": "Neuer", "domicile": 94, "exterieur": 89},
    "Barcelone": {"niveau": "PRO", "pays": "Espagne", "force": 90, "attaque": 91, "defense": 86, "forme": "V-N-V-V-V", "buteur": "Lewandowski", "gardien": "Ter Stegen", "domicile": 90, "exterieur": 84},
    "Arsenal": {"niveau": "PRO", "pays": "Angleterre", "force": 89, "attaque": 87, "defense": 91, "forme": "V-V-N-V-V", "buteur": "Saka", "gardien": "Raya", "domicile": 89, "exterieur": 85},
    "Inter Milan": {"niveau": "PRO", "pays": "Italie", "force": 88, "attaque": 86, "defense": 90, "forme": "V-V-V-N-V", "buteur": "Lautaro", "gardien": "Sommer", "domicile": 89, "exterieur": 84},
    "Liverpool": {"niveau": "PRO", "pays": "Angleterre", "force": 91, "attaque": 92, "defense": 87, "forme": "V-V-V-V-N", "buteur": "Salah", "gardien": "Alisson", "domicile": 93, "exterieur": 85},
    "Dortmund": {"niveau": "PRO", "pays": "Allemagne", "force": 86, "attaque": 87, "defense": 82, "forme": "V-N-V-V-N", "buteur": "Guirassy", "gardien": "Kobel", "domicile": 88, "exterieur": 80},
    "Porto": {"niveau": "PRO", "pays": "Portugal", "force": 84, "attaque": 84, "defense": 83, "forme": "V-V-N-V-V", "buteur": "Samu", "gardien": "Diogo Costa", "domicile": 87, "exterieur": 79},
    "ASEC Mimosas": {"niveau": "FAIBLE", "pays": "Côte d'Ivoire", "force": 62, "attaque": 60, "defense": 58, "forme": "V-N-D-V-N", "buteur": "Konate", "gardien": "Cisse", "domicile": 68, "exterieur": 52},
    "Racing d'Abidjan": {"niveau": "FAIBLE", "pays": "Côte d'Ivoire", "force": 55, "attaque": 54, "defense": 52, "forme": "N-D-V-N-D", "buteur": "Diakite", "gardien": "Kouassi", "domicile": 60, "exterieur": 48},
    "Stade d'Abidjan": {"niveau": "FAIBLE", "pays": "Côte d'Ivoire", "force": 52, "attaque": 50, "defense": 51, "forme": "D-N-V-D-N", "buteur": "N'Guessan", "gardien": "Yao", "domicile": 57, "exterieur": 45},
    "Le Havre": {"niveau": "FAIBLE", "pays": "France", "force": 58, "attaque": 55, "defense": 57, "forme": "D-N-D-N-V", "buteur": "Ayew", "gardien": "Desmas", "domicile": 62, "exterieur": 50},
    "Clermont": {"niveau": "FAIBLE", "pays": "France", "force": 50, "attaque": 48, "defense": 49, "forme": "D-D-N-D-N", "buteur": "Magnin", "gardien": "Ndiaye", "domicile": 55, "exterieur": 42},
    "Lorient": {"niveau": "FAIBLE", "pays": "France", "force": 56, "attaque": 56, "defense": 53, "forme": "N-D-V-D-D", "buteur": "Bamba", "gardien": "Mvogo", "domicile": 61, "exterieur": 47},
    "Etoile du Sahel": {"niveau": "FAIBLE", "pays": "Tunisie", "force": 60, "attaque": 59, "defense": 58, "forme": "V-D-N-V-D", "buteur": "Ben Hmida", "gardien": "Jemal", "domicile": 65, "exterieur": 52},
    "TP Mazembe": {"niveau": "FAIBLE", "pays": "RDC", "force": 61, "attaque": 60, "defense": 59, "forme": "V-V-D-N-V", "buteur": "Likuta", "gardien": "Mounkoro", "domicile": 70, "exterieur": 48},
    "Stade Rennais": {"niveau": "FAIBLE", "pays": "France", "force": 63, "attaque": 62, "defense": 60, "forme": "N-V-D-N-D", "buteur": "Kalimuendo", "gardien": "Mandanda", "domicile": 66, "exterieur": 55},
    "Montpellier": {"niveau": "FAIBLE", "pays": "France", "force": 48, "attaque": 47, "defense": 45, "forme": "D-D-N-D-D", "buteur": "Savanier", "gardien": "Lecomte", "domicile": 52, "exterieur": 40},
}

def normaliser_nom(nom):
    n = str(nom).strip().lower()
    if n in ["psg", "paris", "paris saint-germain", "paris saint germain"]:
        return "PSG"
    for k in EQUIPES.keys():
        if n == k.lower():
            return k
    return str(nom).strip()

def get_equipe(nom):
    vrai_nom = normaliser_nom(nom)
    if vrai_nom in EQUIPES:
        return EQUIPES[vrai_nom]
    return {"niveau": "INCONNU", "pays": "inconnu", "force": 55, "attaque": 55, "defense": 55, "forme": "inconnu", "buteur": "inconnu", "gardien": "inconnu", "domicile": 55, "exterieur": 50}

def calcul_force(nom):
    eq = get_equipe(nom)
    try:
        return round((eq["force"] + eq["attaque"] + eq["defense"] + eq["domicile"]) / 4)
    except:
        return 55

def aller_chercher_sur_web_seul(nom):
    """NIVEAU 2 - IDEE GARDIEN : Si API ne marche pas, equipe.py va seul sur le web, sans cle.
    Utilise TheSportsDB gratuit, sans cle, site public. Ne fait pas de coupon, donne seulement info pour 6 cases."""
    try:
        vrai_nom = normaliser_nom(nom)
        # 1. Cherche l'equipe sur le web, sans cle
        url_equipe = f"https://www.thesportsdb.com/api/v1/json/3/searchteams.php?t={vrai_nom}"
        with urllib.request.urlopen(url_equipe, timeout=5) as reponse:
            data = json.loads(reponse.read().decode("utf-8"))
        equipes_trouvees = data.get("teams")
        if not equipes_trouvees:
            return None
        equipe_web = equipes_trouvees[0]
        id_equipe = equipe_web.get("idTeam")
        if not id_equipe:
            return None

        # 2. Prend les 5 derniers matchs, pour la forme
        url_derniers = f"https://www.thesportsdb.com/api/v1/json/3/eventslast.php?id={id_equipe}"
        with urllib.request.urlopen(url_derniers, timeout=5) as reponse:
            data_derniers = json.loads(reponse.read().decode("utf-8"))
        matchs = data_derniers.get("results", []) or []
        nb_victoires = 0
        for m in matchs[:5]:
            score_dom = m.get("intHomeScore")
            score_ext = m.get("intAwayScore")
            nom_dom = str(m.get("strHomeTeam", "")).lower()
            nom_ext = str(m.get("strAwayTeam", "")).lower()
            if score_dom is None or score_ext is None:
                continue
            try:
                s_dom = int(score_dom)
                s_ext = int(score_ext)
            except:
                continue
            if vrai_nom.lower() in nom_dom and s_dom > s_ext:
                nb_victoires += 1
            if vrai_nom.lower() in nom_ext and s_ext > s_dom:
                nb_victoires += 1

        # 3. Cherche les joueurs, pour buteur et gardien
        url_joueurs = f"https://www.thesportsdb.com/api/v1/json/3/searchplayers.php?t={vrai_nom}"
        buteur_present = True
        gardien_present = True
        try:
            with urllib.request.urlopen(url_joueurs, timeout=5) as reponse:
                data_joueurs = json.loads(reponse.read().decode("utf-8"))
            joueurs = data_joueurs.get("player", []) or []
            for j in joueurs:
                statut = str(j.get("strStatus", "")).lower()
                poste = str(j.get("strPosition", "")).lower()
                if "injur" in statut or "suspend" in statut:
                    if "forward" in poste or "striker" in poste:
                        buteur_present = False
                    if "goalkeeper" in poste:
                        gardien_present = False
        except:
            pass

        # 4. Retourne info avec les 6 cases, comme API
        return {
            "forme": nb_victoires,
            "buteur_present": buteur_present,
            "gardien_present": gardien_present,
            "motivation": 8 if get_equipe(vrai_nom).get("niveau") == "PRO" else 5,
            "jours_repos": 4,
            "mt_fin_favorable": True if get_equipe(vrai_nom).get("niveau") == "PRO" else False,
            "source": "web_seul_sans_cle",
        }
    except Exception:
        return None

def comprendre_equipe(nom, info):
    # 3 NIVEAUX - Ca marche toujours, Gardien
    # Niveau 1 : info de main.py avec API reelle, si dispo
    # Niveau 2 : web seul, sans cle, ton idee
    # Niveau 3 : base fixe, 20 equipes
    if not info:
        info = aller_chercher_sur_web_seul(nom)
    if not info:
        eq = get_equipe(nom)
        forme_str = str(eq.get("forme", ""))
        nb_v = forme_str.count("V")
        info = {
            "forme": nb_v,
            "buteur_present": True,
            "gardien_present": True,
            "motivation": 8 if eq.get("niveau") == "PRO" else 5,
            "jours_repos": 4,
            "mt_fin_favorable": True if eq.get("niveau") == "PRO" else False,
            "source": "base_fixe",
        }
    score = 0
    cases = {}
    if info.get("forme", 0) >= 3:
        cases["forme"] = True
        score += 1
    else:
        cases["forme"] = False
    if info.get("buteur_present", False):
        cases["buteur"] = True
        score += 1
    else:
        cases["buteur"] = False
    if info.get("gardien_present", False):
        cases["gardien"] = True
        score += 1
    else:
        cases["gardien"] = False
    if info.get("motivation", 0) >= 7:
        cases["motivation"] = True
        score += 1
    else:
        cases["motivation"] = False
    if info.get("jours_repos", 0) >= 3:
        cases["repos"] = True
        score += 1
    else:
        cases["repos"] = False
    if info.get("mt_fin_favorable", False):
        cases["mt_fin"] = True
        score += 1
    else:
        cases["mt_fin"] = False
    return {"nom": normaliser_nom(nom), "score": score, "cases": cases, "force_base": calcul_force(nom), "source": info.get("source", "api")}

def duel(equipe_A, equipe_B, info_A=None, info_B=None):
    # UNIQUE fonction duel - Elle remplace duel_kittra + duel(avec info) + tous les alias
    # Appelee par main.py dans detecter_matchs_semaine_auto() et par kittra_cerveau.py
    # Exemple : duel("PSG", "Lorient") ou duel("PSG", "Lorient", info_A, info_B) avec API
    try:
        vrai_A = normaliser_nom(equipe_A)
        vrai_B = normaliser_nom(equipe_B)
        res_A = comprendre_equipe(vrai_A, info_A)
        res_B = comprendre_equipe(vrai_B, info_B)
        force_A = calcul_force(vrai_A)
        force_B = calcul_force(vrai_B)
        ecart_cases = res_A["score"] - res_B["score"]
        diff_force = force_A - force_B
        if ecart_cases >= 3 or diff_force >= 20:
            verdict = "GROS FAVORI"
            mtft = f"X/V ou V/V pour {vrai_A}"
            danger = "DANGER NON"
        elif ecart_cases == 2 or diff_force >= 8:
            verdict = "FAVORI"
            mtft = f"X/V pour {vrai_A}"
            danger = "DANGER NON"
        elif ecart_cases == 1 or (diff_force >= -7 and diff_force < 8):
            verdict = "MATCH SERRE"
            mtft = "X/X ou X/V"
            danger = "DANGER OUI - Match serre, mise PETITE"
        elif ecart_cases == 0 and diff_force == 0:
            verdict = "EGALITE - NE JOUE PAS"
            mtft = "X/X"
            danger = "DANGER OUI - NE JOUE PAS"
        else:
            verdict = "SURPRISE POSSIBLE"
            mtft = f"X/D ou D/D pour {vrai_B}"
            danger = "DANGER NON"
        eq_A = get_equipe(vrai_A)
        eq_B = get_equipe(vrai_B)
        texte = f"equipe.py dit : {vrai_A} force {force_A} ({eq_A['niveau']}, forme {eq_A['forme']}, buteur {eq_A['buteur']}, gardien {eq_A['gardien']}, score 6 cases {res_A['score']}/6, source {res_A.get('source')}) VS {vrai_B} force {force_B} ({eq_B['niveau']}, forme {eq_B['forme']}, buteur {eq_B['buteur']}, gardien {eq_B['gardien']}, score 6 cases {res_B['score']}/6, source {res_B.get('source')}) | {verdict} ecart cases {ecart_cases}, diff force {diff_force} | MTFT probable : {mtft} | {danger}"
        return {"A": res_A, "B": res_B, "force_A": force_A, "force_B": force_B, "ecart": ecart_cases, "diff": diff_force, "verdict": verdict, "mtft": mtft, "danger": danger, "texte": texte}
    except Exception as e:
        return {"A": None, "B": None, "force_A": 55, "force_B": 55, "ecart": 0, "diff": 0, "verdict": "EGALITE - NE JOUE PAS", "mtft": "X/X", "danger": "DANGER OUI", "texte": f"equipe.py erreur, mais je continue : {e} - {equipe_A} vs {equipe_B} - je ne sais pas, le cerveau decide avec petit cahier."}
