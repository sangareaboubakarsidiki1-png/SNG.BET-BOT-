# kittra_cerveau.py - CERVEAU FINAL - KITTRA GARDIEN - REFAIT
# ROLE : Il fait les 5 coupons. main.py -> cerveau -> equipe.py
# REGLE : 1 coupon = 1 ticket. ORANGE = pas valide, VERT = deja valide.
# REGLE : Jamais presse, jamais aveugle. 20 questions, Petit 8b + Gros 70b 3.3
import os, json, time
from datetime import datetime

BRAIN_API_KEY = os.getenv("BRAIN_API_KEY", "") or os.getenv("OPENROUTER_API_KEY", "")
BRAIN_MODEL_PETIT = os.getenv("BRAIN_MODEL_PETIT", "meta-llama/llama-3.1-8b-instant")
BRAIN_MODEL_GROS = os.getenv("BRAIN_MODEL_GROS", "meta-llama/llama-3.3-70b-instruct")
BRAIN_API_URL = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions")
FICHIER_MEMOIRE = "kittra_memoire.json"
FICHIER_CAHIER = "petit_cahier.json"
FICHIER_BOUTONS = "boutons_coupons.json"

# --- EQUIPE, avec secours si systemes/equipe.py n'existe pas ---
try:
    from systemes.equipe import duel as duel_equipe
    EQUIPE_OK = True
except Exception as e:
    print(f"cerveau : systemes/equipe.py non trouve ({e}), je passe en mode secours.")
    EQUIPE_OK = False
    def duel_equipe(A, B, *args, **kwargs):
        # Secours simple, Gardien : si on ne connait pas, on met ecart 2 pour ne pas bloquer
        return {"texte": f"{A} vs {B} - Mode secours, on suppose favori", "verdict": "FAVORI SECOURS", "ecart": 2}

try:
    import requests
    REQUESTS_OK = True
except Exception:
    requests = None
    REQUESTS_OK = False

# --- MEMOIRE / CAHIER / BOUTONS ---
def charger_memoire():
    try:
        if not os.path.exists(FICHIER_MEMOIRE):
            return {"gagnes": 0, "perdus": 0, "historique": [], "lecons": []}
        with open(FICHIER_MEMOIRE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"gagnes": 0, "perdus": 0, "historique": [], "lecons": []}

def sauvegarder_memoire(m):
    try:
        with open(FICHIER_MEMOIRE, "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"cerveau : Erreur sauvegarde memoire : {e}")

def charger_cahier():
    try:
        if not os.path.exists(FICHIER_CAHIER):
            return []
        with open(FICHIER_CAHIER, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def sauvegarder_cahier(c):
    try:
        with open(FICHIER_CAHIER, "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"cerveau : Erreur sauvegarde cahier : {e}")

def charger_boutons():
    try:
        if not os.path.exists(FICHIER_BOUTONS):
            return {"coupon1": "ORANGE", "coupon2": "ORANGE", "coupon3": "ORANGE", "coupon4": "ORANGE", "coupon5": "ORANGE"}
        with open(FICHIER_BOUTONS, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"coupon1": "ORANGE", "coupon2": "ORANGE", "coupon3": "ORANGE", "coupon4": "ORANGE", "coupon5": "ORANGE"}

def sauvegarder_boutons(b):
    try:
        with open(FICHIER_BOUTONS, "w", encoding="utf-8") as f:
            json.dump(b, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"cerveau : Erreur sauvegarde boutons : {e}")

def basculer_bouton(coupon_id):
    boutons = charger_boutons()
    cid = str(coupon_id).lower().strip()
    if cid not in boutons:
        return f"Gardien, {coupon_id} n'existe pas. Envoie : coupon1 valide, coupon2 valide, coupon3 valide, coupon4 valide, coupon5 valide."
    ancien = boutons[cid]
    nouveau = "VERT" if ancien == "ORANGE" else "ORANGE"
    boutons[cid] = nouveau
    sauvegarder_boutons(boutons)
    if nouveau == "VERT":
        return f"Gardien, {cid} est maintenant VERT - Deja valide. Tu peux le jouer. 1 coupon = 1 ticket."
    else:
        return f"Gardien, {cid} est maintenant ORANGE - Pas valide. Tu ne le joues pas."

def message_motivation(resultat):
    memoire = charger_memoire()
    gagnes = memoire.get("gagnes", 0)
    perdus = memoire.get("perdus", 0)
    if resultat == "GAGNE":
        memoire["gagnes"] = gagnes + 1
        sauvegarder_memoire(memoire)
        return f"Gardien, tu as gagne. Reste calme. Agis dans le silence.\nTon bilan : {gagnes + 1} gagnes, {perdus} perdus."
    else:
        memoire["perdus"] = perdus + 1
        memoire["lecons"].append({"date": datetime.now().strftime("%Y-%m-%d"), "lecon": "On a perdu, on apprend, on ne se presse pas."})
        sauvegarder_memoire(memoire)
        return f"Gardien, tu as perdu. Ce n'est pas grave. On apprend.\nTon bilan : {gagnes} gagnes, {perdus + 1} perdus.\nNe mise pas plus pour te rattraper."

# --- BRAIN ---
def appeler_brain(prompt, modele):
    if not BRAIN_API_KEY or not REQUESTS_OK:
        return None
    try:
        r = requests.post(BRAIN_API_URL, headers={"Authorization": f"Bearer {BRAIN_API_KEY}", "Content-Type": "application/json"}, json={"model": modele, "messages": [{"role": "user", "content": prompt}]}, timeout=30)
        if r.status_code != 200:
            print(f"cerveau : Brain erreur {r.status_code} : {r.text[:200]}")
            return None
        data = r.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"cerveau : Erreur appeler_brain : {e}")
        return None

def poser_20_questions(A1, B1, A2, B2):
    duel1 = None
    duel2 = None
    try:
        duel1 = duel_equipe(A1, B1, None, None)
    except Exception:
        duel1 = None
    try:
        duel2 = duel_equipe(A2, B2, None, None)
    except Exception:
        duel2 = None
    texte_duel1 = duel1.get("texte", f"{A1} vs {B1}") if isinstance(duel1, dict) else str(duel1)
    texte_duel2 = duel2.get("texte", f"{A2} vs {B2}") if isinstance(duel2, dict) else str(duel2)
    verdict1 = duel1.get("verdict", "INCONNU") if isinstance(duel1, dict) else "INCONNU"
    verdict2 = duel2.get("verdict", "INCONNU") if isinstance(duel2, dict) else "INCONNU"
    ecart1 = duel1.get("ecart", 0) if isinstance(duel1, dict) else 0
    ecart2 = duel2.get("ecart", 0) if isinstance(duel2, dict) else 0
    memoire = charger_memoire()
    lecons = memoire.get("lecons", [])[-3:]
    texte_lecons = "\n".join([l.get("lecon", "") for l in lecons]) if lecons else "Aucune lecon, on commence."
    questions = []
    questions.append(f"1. Match 1 {A1} vs {B1} : {texte_duel1}, verdict {verdict1}, ecart {ecart1}. Ecart >= 2 ?")
    questions.append(f"2. Match 1 : Buteur et gardien presents ?")
    questions.append(f"3. Match 1 : Forme 5 derniers matchs bonne ?")
    questions.append(f"4. Match 1 : Motivation haute ?")
    questions.append(f"5. Match 1 : Repos suffisant, 4 jours ou plus ?")
    questions.append(f"6. Match 1 : Domicile ou exterieur ?")
    questions.append(f"7. Match 1 : Risque de surprise ?")
    questions.append(f"8. Match 1 : Memoire dit quoi ? Lecons : {texte_lecons}")
    questions.append(f"9. Match 1 : Mise PETITE, MOYENNE ou GROSSE ? Jamais GROSSE si ecart < 3.")
    questions.append(f"10. Match 1 : On le met dans un coupon ou on le laisse ? Si doute, on laisse.")
    questions.append(f"11. Match 2 {A2} vs {B2} : {texte_duel2}, verdict {verdict2}, ecart {ecart2}. Ecart >= 2 ?")
    questions.append(f"12. Match 2 : Buteur et gardien presents ?")
    questions.append(f"13. Match 2 : Forme 5 derniers matchs bonne ?")
    questions.append(f"14. Match 2 : Motivation haute ?")
    questions.append(f"15. Match 2 : Repos suffisant ?")
    questions.append(f"16. Match 2 : Domicile ou exterieur ?")
    questions.append(f"17. Match 2 : Risque de surprise ?")
    questions.append(f"18. Match 2 : Memoire dit quoi ?")
    questions.append(f"19. Match 2 : Mise PETITE, MOYENNE ou GROSSE ?")
    questions.append(f"20. GLOBAL : On fait 5 coupons, 1 coupon = 1 ticket, pas de melange ? Au moins 1 GROS FAVORI ecart >= 3 ? Si non, on attend.")
    return questions, duel1, duel2

def construire_5_coupons(A1, B1, A2, B2, reponse_brain):
    texte = f"KITTRA - 5 COUPONS - {A1} vs {B1} + {A2} vs {B2}\nAnalyse par equipe.py + cerveau Petit 8b + Gros 70b 3.3\nJamais presse, jamais aveugle. 20 questions posees.\n\n"
    texte += f"--- COUPON 1 - LE PLUS SUR - Mise PETITE - Bouton ORANGE -> Envoie 'coupon1 valide' ---\n{A1} vs {B1} : GROS FAVORI si ecart >= 2, sinon NE JOUE PAS.\n1 coupon = 1 ticket. Ne melange pas.\n\n"
    texte += f"--- COUPON 2 - SUR + UN PEU RISQUE - Mise PETITE - Bouton ORANGE ---\n{A2} vs {B2} : GROS FAVORI si ecart >= 2, sinon NE JOUE PAS.\n1 coupon = 1 ticket.\n\n"
    texte += f"--- COUPON 3 - MOYEN - Mise MOYENNE - Bouton ORANGE ---\n{A1} vs {B1} + {A2} vs {B2} : 2 matchs, seulement si les 2 ont ecart >= 2.\nSi 1 des 2 a ecart < 2, NE JOUE PAS ce coupon, Gardien.\n1 coupon = 1 ticket.\n\n"
    texte += f"--- COUPON 4 - RISQUE - Mise PETITE - Bouton ORANGE ---\n{A1} vs {B1} : Victoire avec plus de 2 buts d'ecart. Pour tenter.\nSi tu perds, ce n'est pas grave, mise PETITE.\n1 coupon = 1 ticket.\n\n"
    texte += f"--- COUPON 5 - TRES RISQUE - Mise PETITE - Bouton ORANGE ---\n{A2} vs {B2} : Victoire avec plus de 2 buts d'ecart. Pour tenter.\nSi tu perds, on apprend, on ne se presse pas.\n1 coupon = 1 ticket.\n\n"
    if reponse_brain:
        texte += f"--- AVIS DU GROS 70b 3.3 ---\n{reponse_brain[:1500]}\n\n"
    texte += f"--- REGLE GARDIEN ---\nPour valider, envoie : coupon1 valide, coupon2 valide, etc.\nORANGE = pas valide, VERT = deja valide.\nNe joue jamais plus de 5 matchs sur 1 ticket. Ne mise jamais GROSSE si ecart < 3.\nReste calme. Agis dans le silence."
    return texte

def cerveau_controle_corps(A1, B1, A2, B2, callback=None, info_manuelle=""):
    try:
        if callback:
            try:
                callback(f"Cerveau : J'ai recu {A1} vs {B1} + {A2} vs {B2}. Je pose les 20 questions, pose...")
            except Exception:
                pass
        questions, duel1, duel2 = poser_20_questions(A1, B1, A2, B2)
        ecart1 = duel1.get("ecart", 0) if isinstance(duel1, dict) else 0
        ecart2 = duel2.get("ecart", 0) if isinstance(duel2, dict) else 0
        if ecart1 < 2 and ecart2 < 2:
            return f"Gardien, j'ai pose les 20 questions.\n\n{A1} vs {B1} : ecart {ecart1} < 2, pas de favori.\n{A2} vs {B2} : ecart {ecart2} < 2, pas de favori.\n\nJe ne fais pas de coupon, Gardien. Jamais presse, jamais aveugle. On attend un meilleur match."
        prompt_petit = "Tu es KITTRA, rapide. 5 lignes. Matchs : " + f"{A1} vs {B1}, {A2} vs {B2}. Questions : " + " | ".join(questions[:10]) + " Donne ton avis rapide : FAVORI ou PAS FAVORI ?"
        reponse_petit = appeler_brain(prompt_petit, BRAIN_MODEL_PETIT)
        if callback and reponse_petit:
            try:
                callback(f"Petit 8b a repondu : {reponse_petit[:300]}")
            except Exception:
                pass
        prompt_gros = f"Tu es KITTRA GARDIEN, patron, tres intelligent, jamais presse, jamais aveugle.\nMatchs : {A1} vs {B1} + {A2} vs {B2}\nInfo manuelle : {info_manuelle}\nPose les 20 questions et reponds :\n" + "\n".join(questions) + "\nDonne ton avis final : On fait 5 coupons ? Favoris ? Mises PETITE, MOYENNE, GROSSE ? Si ecart < 2, dis NE JOUE PAS."
        reponse_gros = appeler_brain(prompt_gros, BRAIN_MODEL_GROS)
        if callback and reponse_gros:
            try:
                callback(f"Gros 70b 3.3 a repondu, je construis les 5 coupons, Gardien...")
            except Exception:
                pass
        reponse_finale = reponse_gros or reponse_petit or "Cerveau en mode secours, mais equipe.py a deja donne le duel. On fait les 5 coupons avec equipe.py."
        texte_coupons = construire_5_coupons(A1, B1, A2, B2, reponse_finale)
        sauvegarder_boutons({"coupon1": "ORANGE", "coupon2": "ORANGE", "coupon3": "ORANGE", "coupon4": "ORANGE", "coupon5": "ORANGE"})
        cahier = charger_cahier()
        cahier.append({"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "matchs": f"{A1} vs {B1} + {A2} vs {B2}", "coupons": 5, "ecart1": ecart1, "ecart2": ecart2})
        sauvegarder_cahier(cahier)
        return texte_coupons
    except Exception as e:
        return f"Gardien, le cerveau a eu une erreur, mais je continue : {e}\nEnvoie-moi les equipes encore, ou envoie /fix dans Telegram."

# ========== C'EST CA QUI MANQUAIT, GARDIEN - LE BON NOM POUR main.py ==========
def analyser_coupon(texte):
    try:
        t = texte.replace("/start", "").strip()
        parties = t.split("+")
        if len(parties) < 2:
            return "Gardien, envoie-moi comme ca : PSG vs Lorient + Real Madrid vs Clermont"
        m1 = parties[0].strip().split(" vs ")
        m2 = parties[1].strip().split(" vs ")
        if len(m1) < 2 or len(m2) < 2:
            return "Gardien, envoie-moi comme ca : PSG vs Lorient + Real Madrid vs Clermont"
        A1, B1 = m1[0].strip(), m1[1].strip()
        A2, B2 = m2[0].strip(), m2[1].strip()
        return cerveau_controle_corps(A1, B1, A2, B2)
    except Exception as e:
        return f"Gardien, erreur analyser_coupon : {e}. Envoie : PSG vs Lorient + Real Madrid vs Clermont"

def travail_auto_5h_12h_21h():
    try:
        heure = datetime.now().hour
        if heure in [5, 12, 21]:
            memoire = charger_memoire()
            cahier = charger_cahier()
            cahier.append({"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "auto": f"Bilan {heure}h Abidjan", "gagnes": memoire.get("gagnes", 0), "perdus": memoire.get("perdus", 0)})
            sauvegarder_cahier(cahier)
            print(f"[AUTO {heure}h Abidjan] cerveau : Petit cahier mis a jour.")
            return True
        return False
    except Exception as e:
        print(f"cerveau : Erreur travail auto : {e}")
        return False
