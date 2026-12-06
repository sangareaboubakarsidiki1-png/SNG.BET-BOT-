# kittra_coupons.py - SNG V6.4 - 5 coupons MEME match + Over calcule
OPPOSE = {"V1/V1":"X/X","X/V1":"V2/X","V2/V1":"X/V2","V1/X":"V2/V2",
          "X/X":"V1/V1","V2/X":"X/V1","V1/V2":"X/X","X/V2":"V2/V1",
          "V2/V2":"V1/X","V1/2X":"V2/X","V2/1X":"X/V1"}

def _over_calcule(stats):
    # CORRIGE : Avant Over 1.5 en dur a 60%. Maintenant calcule avec vrais buts API
    if not stats or stats.get("nb", 0) == 0:
        return "Over 1.5 buts", 60
    total_buts = stats.get("buts_A", 0) + stats.get("buts_B", 0)
    nb = max(1, stats.get("nb", 1))
    moyenne = total_buts / nb  # buts par match pour les 2 equipes combinees
    # Ex: Villarreal 2.8 + Sabah 1.4 = 4.2 -> Over 3.5
    if moyenne >= 3.8:
        return "Over 3.5 buts", 78
    if moyenne >= 3.0:
        return "Over 2.5 buts", 75
    if moyenne >= 2.2:
        return "Over 2.5 buts", 65
    return "Over 1.5 buts", 60

def construire_coupons(A, B, ana, stats=None):
    s = ana["mtfin_sur"]
    o = OPPOSE.get(s, "X/X")
    txt_all = (ana["rep70"] + ana["rep8"]).lower()
    nb_manquant = txt_all.count("manquant")
    pct = ana["pct_V1"]
    if nb_manquant >= 2 and pct > 60:
        pct = 50; s = "X/X"; o = "V1/V1"
    mises = ["10%", "30%", "20%", "20%", "20%"] if nb_manquant >= 2 else ["40%", "20%", "20%", "10%", "10%"]
    over_txt, over_pct = _over_calcule(stats)
    return [
        {"id": "coupon1", "nom": "COUPON 1 - SUR - SIMPLE", "contenu": f"{A} vs {B} = {s}", "pct": pct, "mise": mises[0], "exp": "Choix principal du cerveau."},
        {"id": "coupon2", "nom": "COUPON 2 - PRUDENT - DOUBLE CHANCE", "contenu": f"{A} vs {B} = 1X si SUR=V1, sinon 2X", "pct": max(15, 100-pct), "mise": mises[1], "exp": "Protection si match tourne."},
        {"id": "coupon3", "nom": "COUPON 3 - OPPOSE", "contenu": f"{A} vs {B} = {o}", "pct": max(10, 100-pct-10), "mise": mises[2], "exp": f"Oppose de SUR: {o}."},
        {"id": "coupon4", "nom": "COUPON 4 - OVER / UNDER", "contenu": f"{A} vs {B} = {over_txt}", "pct": over_pct, "mise": mises[3], "exp": "Over calcule avec vrais buts API."},
        {"id": "coupon5", "nom": "COUPON 5 - MT/FIN SECURISE", "contenu": f"{A} vs {B} = {s} OU {o}", "pct": 55, "mise": mises[4], "exp": "Couverture SUR + OPPOSE."},
    ], (s, o)
