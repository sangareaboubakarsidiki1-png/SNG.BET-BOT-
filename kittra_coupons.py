# kittra_coupons.py - SNG V7.5 - 5 coupons MEME match + Calcul STRICT
# CORRIGE V7.5 : On utilise V1 / N / V2 du cerveau, on n'invente plus avec 100-pct
OPPOSE = {"V1/V1":"X/X","X/V1":"V2/X","V2/V1":"X/V2","V1/X":"V2/V2", "X/X":"V1/V1","V2/X":"X/V1","V1/V2":"X/X","X/V2":"V2/V1", "V2/V2":"V1/X","V1/2X":"V2/X","V2/1X":"X/V1"}

def _over_calcule(stats):
    # Si on n'a pas de vrais buts, on met Over 1.5 a 60%, on n'invente pas 78%
    if not stats or stats.get("nb", 0) == 0:
        return "Over 1.5 buts", 60
    total_buts = stats.get("buts_A", 0) + stats.get("buts_B", 0)
    nb = max(1, stats.get("nb", 1))
    moyenne = total_buts / nb
    if moyenne >= 3.8:
        return "Over 3.5 buts", 78
    if moyenne >= 3.0:
        return "Over 2.5 buts", 75
    if moyenne >= 2.2:
        return "Over 2.5 buts", 65
    return "Over 1.5 buts", 60

def construire_coupons(A, B, ana, stats=None):
    # V7.5 : On lit le CALCUL STRICT du cerveau, pas un seul pct
    v1 = ana.get("pct_V1", 33)
    n_pct = ana.get("pct_N", 34)
    v2 = ana.get("pct_V2", 33)
    # Si l'ancien code a mis pct_strict, on l'utilise
    if "pct_strict" in ana and ana["pct_strict"]:
        try:
            v1, n_pct, v2 = ana["pct_strict"]
        except Exception:
            pass

    s = ana.get("mtfin_sur", "V1/V1")
    o = OPPOSE.get(s, "X/X")

    txt_all = (ana.get("rep70", "") + ana.get("rep8", "")).lower()
    nb_manquant = txt_all.count("manquant")

    # V7.5 : Si trop de Manquant, on force 33-34-33, on n'invente pas
    if nb_manquant >= 2:
        v1, n_pct, v2 = 33, 34, 33
        s = "X/X"
        o = "V1/V1"

    # V7.5 : SUR = celui avec le plus haut % parmi V1 / N / V2
    if v1 >= n_pct and v1 >= v2:
        sur_pct = v1
        sur_choix = "V1"
        double_txt = "1X"
        double_pct = v1 + n_pct - 6  # -6% pour le risque, mais base = vrai calcul
        oppose_pct = v2  # OPPOSE = V2, pas 100 - pct
    elif v2 >= v1 and v2 >= n_pct:
        sur_pct = v2
        sur_choix = "V2"
        double_txt = "2X"
        double_pct = v2 + n_pct - 6
        oppose_pct = v1
    else:
        sur_pct = n_pct
        sur_choix = "N"
        double_txt = "1X"
        double_pct = v1 + n_pct - 6
        oppose_pct = v1

    # On bloque les % pour ne jamais avoir 90% faux
    sur_pct = max(10, min(75, sur_pct))
    double_pct = max(15, min(85, double_pct))
    oppose_pct = max(10, min(75, oppose_pct))

    # Mises : si Manquant, on mise petit sur SUR, gros sur PRUDENT
    if nb_manquant >= 2:
        mises = ["10%", "30%", "20%", "20%", "20%"]
    else:
        mises = ["40%", "20%", "20%", "10%", "10%"]

    over_txt, over_pct = _over_calcule(stats)

    # V7.5 : Coupon 5 = SUR OU OPPOSE, donc sur_pct + oppose_pct - risque, pas 55 en dur
    coupon5_pct = max(10, min(85, sur_pct + oppose_pct - 15))

    # Pour Coupon 1, on utilise le vrai SUR du cerveau
    # Si SUR = V1, Coupon 1 = V1/V1, sinon si SUR = V2, Coupon 1 = V2/V2
    if sur_choix == "V1":
        coupon1_contenu = f"{A} vs {B} = {s}"
    elif sur_choix == "V2":
        coupon1_contenu = f"{A} vs {B} = {s}"
    else:
        coupon1_contenu = f"{A} vs {B} = X/X"

    return [
        {"id": "coupon1", "nom": "COUPON 1 - SUR - SIMPLE", "contenu": coupon1_contenu, "pct": sur_pct, "mise": mises[0], "exp": f"Choix principal du cerveau. Calcul strict V1 {v1}% - N {n_pct}% - V2 {v2}%."},
        {"id": "coupon2", "nom": "COUPON 2 - PRUDENT - DOUBLE CHANCE", "contenu": f"{A} vs {B} = {double_txt}", "pct": double_pct, "mise": mises[1], "exp": "Protection. Double Chance = SUR + Nul - risque."},
        {"id": "coupon3", "nom": "COUPON 3 - OPPOSE", "contenu": f"{A} vs {B} = {o}", "pct": oppose_pct, "mise": mises[2], "exp": f"Oppose de SUR: {o}."},
        {"id": "coupon4", "nom": "COUPON 4 - OVER / UNDER", "contenu": f"{A} vs {B} = {over_txt}", "pct": over_pct, "mise": mises[3], "exp": "Over calcule avec vrais buts API, sinon 60%."},
        {"id": "coupon5", "nom": "COUPON 5 - MT/FIN SECURISE", "contenu": f"{A} vs {B} = {s} OU {o}", "pct": coupon5_pct, "mise": mises[4], "exp": "Couverture SUR + OPPOSE."},
    ], (s, o)
