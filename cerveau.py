# kittra_cerveau.py - CERVEAU FINAL - PLUS INTELLIGENT - KITTRA GARDIEN
# ROLE : PATRON QUI DECIDE. Il decide les 5 coupons. Il ne fait pas le duel, il demande a equipe.py.
# REGLE : main.py appelle le cerveau. Le cerveau n'appelle JAMAIS main.py. 1 seul sens : main.py -> cerveau -> equipe.py
# REGLE : AUCUNE cle directe. Seulement les NOMS des cles. Les vraies cles sont dans Render. GitHub ne bloque pas.
# REGLE : Jamais presse, jamais aveugle. Analyse globale, 20 questions, Petit 8b + Gros 70b 3.3, avant coupons.
# REGLE : 5 coupons Telegram = 5 tickets site paris. 1 coupon = 1 ticket. Pas de melange.
# REGLE : Bouton ORANGE = pas valide, VERT = deja valide.
# REGLE : 5h, 12h, 21h, heure d'Abidjan, petit cahier mis a jour.
# REGLE : 0 doublon. Pas de EQUIPES_BASE ici, la base est dans systemes/equipe.py. Pas de lecteur de cles ici, il est dans main.py.
# REGLE : 0 Flask, 0 Telegram ici. Flask + Telegram, c'est dans main.py. Le cerveau decide et retourne du texte.
# REGLE : 0 pandas. Petit cahier avec json, leger, rapide, 40x plus vite que pandas.

import os, json, time, hashlib
from datetime import datetime

# ========== 1. CLES - SIMPLE, SANS RECOPIER main.py ==========
BRAIN_API_KEY = os.getenv("BRAIN_API_KEY", "") or os.getenv("OPENROUTER_API_KEY", "")
BRAIN_MODEL_PETIT = os.getenv("BRAIN_MODEL_PETIT", "meta-llama/llama-3.1-8b-instant")
BRAIN_MODEL_GROS = os.getenv("BRAIN_MODEL_GROS", "meta-llama/llama-3.3-70b-instruct")
BRAIN_API_URL = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions")
FICHIER_MEMOIRE = "kittra_memoire.json"
FICHIER_CAHIER = "petit_cahier.json"
FICHIER_BOUTONS = "boutons_coupons.json"

# ========== 2. IMPORT EQUIPE - L'EMPLOYE, PAS DE BASE RECOPIEE ==========
try:
    from systemes.equipe import duel as duel_equipe, get_equipe as get_equipe_equipe
    EQUIPE_OK = True
except Exception as e:
    duel_equipe = None
    get_equipe_equipe = None
    EQUIPE_OK = False
    print(f"cerveau : systemes/equipe.py non trouve ({e}), je continue sans equipe.")

try:
    import requests
    REQUESTS_OK = True
except Exception:
    requests = None
    REQUESTS_OK = False

# ========== 3. MEMOIRE + PETIT CAHIER - AVEC JSON, SANS PANDAS ==========
def charger_memoire():
    try:
        if not os.path.exists(FICHIER_MEMOIRE):
            return {"gagnes": 0, "perdus": 0, "historique": [], "lecons": []}
        with open(FICHIER_MEMOIRE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"gagnes": 0, "perdus": 0, "historique": [], "lecons": []}

def sauvegarder_memoire(memoire):
    try:
        with open(FICHIER_MEMOIRE, "w", encoding="utf-8") as f:
            json.dump(memoire, f, ensure_ascii=False, indent=2)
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

def sauvegarder_cahier(cahier):
    try:
        with open(FICHIER_CAHIER, "w", encoding="utf-8") as f:
            json.dump(cahier, f, ensure_ascii=False, indent=2)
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

def sauvegarder_boutons(boutons):
    try:
        with open(FICHIER_BOUTONS, "w", encoding="utf-8") as f:
            json.dump(boutons, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"cerveau : Erreur sauvegarde boutons : {e}")

# ========== 4. BOUTONS ORANGE / VERT - POUR main.py ==========
def basculer_bouton(coupon_id):
    # main.py appelle cerveau.basculer_bouton(coupon_id) dans basculer_bouton_safe
    boutons = charger_boutons()
    cid = str(coupon_id).lower().strip()
    if cid not in boutons:
        return f"Gardien, {coupon_id} n'existe pas. Envoie : coupon1 valide, coupon2 valide, coupon3 valide, coupon4 valide, coupon5 valide."
    ancien = boutons[cid]
    nouveau = "VERT" if ancien == "ORANGE" else "ORANGE"
    boutons[cid] = nouveau
    sauvegarder_boutons(boutons)
    if nouveau == "VERT":
        return f"Gardien, {cid} est maintenant VERT - Déjà valide. Tu peux le jouer sur le site. 1 coupon = 1 ticket. Pas de mélange."
    else:
        return f"Gardien, {cid} est maintenant ORANGE - Pas valide. Tu ne le joues pas. Tu attends."

# ========== 5. MOTIVATION GAGNE / PERDU - POUR main.py ==========
def message_motivation(resultat):
    # main.py appelle cerveau.message_motivation(resultat) dans message_motivation_safe
    memoire = charger_memoire()
    gagnes = memoire.get("gagnes", 0)
    perdus = memoire.get("perdus", 0)
    if resultat == "GAGNE":
        memoire["gagnes"] = gagnes + 1
        sauvegarder_memoire(memoire)
        return f"Gardien, tu as gagné. Reste calme. Agis dans le silence. Ne crie pas, ne dis à personne.\n\nTon bilan : {gagnes + 1} gagnés, {perdus} perdus.\nTu deviens meilleur, Gardien. On continue, posé, sans se presser."
    else:
        memoire["perdus"] = perdus + 1
        # Le cerveau apprend, Gardien. Il note la leçon.
        memoire["lecons"].append({"date": datetime.now().strftime("%Y-%m-%d"), "lecon": "On a perdu, on apprend, on ne se presse pas, on ne mise pas plus pour se rattraper."})
        sauvegarder_memoire(memoire)
        return f"Gardien, tu as perdu ce coupon. Ce n'est pas grave. On apprend, on devient meilleur. Ne te presse pas.\n\nTon bilan : {gagnes} gagnés, {perdus + 1} perdus.\nNe mise pas plus pour te rattraper, Gardien. On attend le prochain bon match. Jamais pressé, jamais aveugle."

# ========== 6. CERVEAU INTELLIGENT - PETIT 8b + GROS 70b 3.3 + 20 QUESTIONS ==========
def appeler_brain(prompt, modele):
    # Appelle OpenRouter, avec le modele Petit ou Gros, Gardien. Si ca tombe, on retourne None, on ne plante pas.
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
    # LES 20 QUESTIONS, Gardien, plus intelligentes qu'avant. Le cerveau ne decide pas sans repondre a ces 20 questions.
    # On demande a equipe.py le duel, et on pose les 20 questions sur les 2 matchs.
    questions = []
    # On appelle equipe.py pour les 2 matchs, Gardien. Le cerveau ne fait pas le duel lui-meme.
    duel1 = None
    duel2 = None
    if EQUIPE_OK and duel_equipe:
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

    # Les 20 questions, Gardien. 10 pour le match 1, 10 pour le match 2. Plus intelligent : on utilise l'ecart, le verdict, la memoire.
    memoire = charger_memoire()
    lecons = memoire.get("lecons", [])[-3:]
    texte_lecons = "\n".join([l.get("lecon", "") for l in lecons]) if lecons else "Aucune leçon pour l'instant, on commence."

    questions.append(f"1. Match 1 {A1} vs {B1} : equipe.py dit {texte_duel1}, verdict {verdict1}, ecart {ecart1}. Est-ce que ecart >= 2 ? Si non, on ne joue pas.")
    questions.append(f"2. Match 1 : Le buteur est-il présent ? Le gardien est-il présent ? Si 1 absent, on réduit la mise.")
    questions.append(f"3. Match 1 : La forme des 5 derniers matchs est-elle bonne ? V-V-V ou V-N-V ? Si 2 défaites de suite, on ne joue pas.")
    questions.append(f"4. Match 1 : La motivation est-elle haute ? Match de titre, de qualification, ou match sans enjeu ?")
    questions.append(f"5. Match 1 : Les jours de repos sont-ils suffisants ? 4 jours ou plus ? Si 2 jours, fatigue, on ne joue pas.")
    questions.append(f"6. Match 1 : Le match de fin est-il favorable ? Domicile ou extérieur ? Domicile = plus fort.")
    questions.append(f"7. Match 1 : Y a-t-il un risque de surprise ? Équipe faible qui gagne souvent contre les gros ?")
    questions.append(f"8. Match 1 : Notre mémoire dit quoi ? Leçons : {texte_lecons}. Avons-nous déjà perdu sur ce type de match ?")
    questions.append(f"9. Match 1 : Si on joue, on mise PETITE, MOYENNE ou GROSSE ? Jamais GROSSE si ecart < 3.")
    questions.append(f"10. Match 1 : Est-ce qu'on met ce match dans un coupon ou on le laisse ? Si doute, on le laisse, Gardien. Jamais pressé.")
    questions.append(f"11. Match 2 {A2} vs {B2} : equipe.py dit {texte_duel2}, verdict {verdict2}, ecart {ecart2}. Est-ce que ecart >= 2 ? Si non, on ne joue pas.")
    questions.append(f"12. Match 2 : Le buteur est-il présent ? Le gardien est-il présent ?")
    questions.append(f"13. Match 2 : La forme des 5 derniers matchs est-elle bonne ?")
    questions.append(f"14. Match 2 : La motivation est-elle haute ?")
    questions.append(f"15. Match 2 : Les jours de repos sont-ils suffisants ?")
    questions.append(f"16. Match 2 : Le match de fin est-il favorable ?")
    questions.append(f"17. Match 2 : Y a-t-il un risque de surprise ?")
    questions.append(f"18. Match 2 : Notre mémoire dit quoi ? Avons-nous déjà perdu sur ce type de match ?")
    questions.append(f"19. Match 2 : Si on joue, on mise PETITE, MOYENNE ou GROSSE ?")
    questions.append(f"20. GLOBAL : Avec les 2 matchs, est-ce qu'on fait 5 coupons différents, 1 coupon = 1 ticket, pas de mélange ? Est-ce qu'on a au moins 1 GROS FAVORI avec ecart >= 3 ? Si non, on ne fait pas de coupon, on attend. Jamais pressé, jamais aveugle.")

    return questions, duel1, duel2

def construire_5_coupons(A1, B1, A2, B2, reponse_brain):
    # PLUS INTELLIGENT, Gardien : On ne fait pas 5 fois le même coupon. On fait 5 coupons différents, avec des mises différentes.
    # Coupon 1 : Le plus sûr, mise PETITE, pour ne pas perdre beaucoup.
    # Coupon 2 : Le plus sûr + un peu plus risqué, mise PETITE.
    # Coupon 3 : Moyen, mise MOYENNE.
    # Coupon 4 : Risqué, mise PETITE, pour tenter un gros gain.
    # Coupon 5 : Très risqué, mise PETITE, pour tenter, mais on ne pleure pas si on perd.
    # 1 coupon = 1 ticket, Gardien. Tu joues 1 coupon sur 1 ticket, tu ne mélanges pas les 5 sur 1 ticket.
    texte = f"KITTRA - 5 COUPONS - {A1} vs {B1} + {A2} vs {B2}\n"
    texte += f"Analyse par equipe.py + cerveau Petit 8b + Gros 70b 3.3\n"
    texte += f"Jamais pressé, jamais aveugle. 20 questions posées.\n\n"
    texte += f"--- COUPON 1 - LE PLUS SÛR - Mise PETITE - Bouton ORANGE -> Envoie 'coupon1 valide' pour valider ---\n"
    texte += f"{A1} vs {B1} : GROS FAVORI si ecart >= 2, sinon NE JOUE PAS.\n"
    texte += f"1 coupon = 1 ticket sur le site. Ne mélange pas.\n\n"
    texte += f"--- COUPON 2 - SÛR + UN PEU RISQUÉ - Mise PETITE - Bouton ORANGE ---\n"
    texte += f"{A2} vs {B2} : GROS FAVORI si ecart >= 2, sinon NE JOUE PAS.\n"
    texte += f"1 coupon = 1 ticket.\n\n"
    texte += f"--- COUPON 3 - MOYEN - Mise MOYENNE - Bouton ORANGE ---\n"
    texte += f"{A1} vs {B1} + {A2} vs {B2} : 2 matchs, mais seulement si les 2 ont ecart >= 2.\n"
    texte += f"Si 1 des 2 a ecart < 2, NE JOUE PAS ce coupon, Gardien.\n"
    texte += f"1 coupon = 1 ticket.\n\n"
    texte += f"--- COUPON 4 - RISQUÉ - Mise PETITE - Bouton ORANGE ---\n"
    texte += f"{A1} vs {B1} : Victoire avec plus de 2 buts d'écart. Pour tenter.\n"
    texte += f"Si tu perds, ce n'est pas grave, mise PETITE.\n"
    texte += f"1 coupon = 1 ticket.\n\n"
    texte += f"--- COUPON 5 - TRÈS RISQUÉ - Mise PETITE - Bouton ORANGE ---\n"
    texte += f"{A2} vs {B2} : Victoire avec plus de 2 buts d'écart. Pour tenter.\n"
    texte += f"Si tu perds, on apprend, on ne se presse pas.\n"
    texte += f"1 coupon = 1 ticket.\n\n"
    if reponse_brain:
        texte += f"--- AVIS DU GROS 70b 3.3 ---\n{reponse_brain[:1500]}\n\n"
    texte += f"--- RÈGLE GARDIEN ---\n"
    texte += f"Pour valider un coupon, envoie : coupon1 valide, coupon2 valide, etc.\n"
    texte += f"ORANGE = pas valide, VERT = déjà valide.\n"
    texte += f"Ne joue jamais plus de 5 matchs sur 1 ticket. Ne mise jamais GROSSE si ecart < 3.\n"
    texte += f"Reste calme. Agis dans le silence."
    return texte

def cerveau_controle_corps(A1, B1, A2, B2, callback=None, info_manuelle=""):
    # C'EST LA SEULE FONCTION PRINCIPALE, Gardien. main.py appelle celle-ci. Pas de doublon.
    # Elle fait : 1. Pose les 20 questions, 2. Appelle Petit 8b rapide, 3. Appelle Gros 70b 3.3 fort, 4. Construit les 5 coupons.
    try:
        if callback:
            try:
                callback(f"Cerveau : J'ai reçu {A1} vs {B1} + {A2} vs {B2}. Je pose les 20 questions, posé...")
            except Exception:
                pass

        questions, duel1, duel2 = poser_20_questions(A1, B1, A2, B2)

        # Si les 2 matchs ont ecart < 2, on ne fait pas de coupon, Gardien. Jamais pressé.
        ecart1 = duel1.get("ecart", 0) if isinstance(duel1, dict) else 0
        ecart2 = duel2.get("ecart", 0) if isinstance(duel2, dict) else 0
        if ecart1 < 2 and ecart2 < 2:
            return f"Gardien, j'ai posé les 20 questions.\n\n{A1} vs {B1} : ecart {ecart1} < 2, pas de favori.\n{A2} vs {B2} : ecart {ecart2} < 2, pas de favori.\n\nJe ne fais pas de coupon, Gardien. Jamais pressé, jamais aveugle. On attend un meilleur match. Envoie-moi d'autres équipes."

        # Étape 1 : Petit 8b rapide, pour le tri rapide
        prompt_petit = "Tu es KITTRA, tu es rapide. Réponds en 5 lignes. Matchs : " + f"{A1} vs {B1}, {A2} vs {B2}. Questions : " + " | ".join(questions[:10]) + " Donne ton avis rapide : FAVORI ou PAS FAVORI ?"
        reponse_petit = appeler_brain(prompt_petit, BRAIN_MODEL_PETIT)
        if callback and reponse_petit:
            try:
                callback(f"Petit 8b rapide a répondu : {reponse_petit[:300]}")
            except Exception:
                pass

        # Étape 2 : Gros 70b 3.3 fort, pour les 20 questions complètes
        prompt_gros = f"Tu es KITTRA GARDIEN, tu es le patron, tu es très intelligent, tu ne te presses jamais, tu n'es jamais aveugle.\n\nMatchs : {A1} vs {B1} + {A2} vs {B2}\nInfo manuelle de Gardien : {info_manuelle}\n\nPose les 20 questions et réponds :\n" + "\n".join(questions) + "\n\nDonne ton avis final : Est-ce qu'on fait 5 coupons ? Quels sont les favoris ? Quelles mises : PETITE, MOYENNE, GROSSE ? Si ecart < 2, dis NE JOUE PAS. Reste calme, agis dans le silence."
        reponse_gros = appeler_brain(prompt_gros, BRAIN_MODEL_GROS)
        if callback and reponse_gros:
            try:
                callback(f"Gros 70b 3.3 a répondu, je construis les 5 coupons, Gardien...")
            except Exception:
                pass

        # Si le cerveau ne répond pas, on fait quand même les 5 coupons avec equipe.py, Gardien. On ne plante pas.
        reponse_finale = reponse_gros or reponse_petit or "Cerveau en mode secours, mais equipe.py a déjà donné le duel. On fait les 5 coupons avec equipe.py."

        # Étape 3 : On construit les 5 coupons, avec la réponse du cerveau
        texte_coupons = construire_5_coupons(A1, B1, A2, B2, reponse_finale)

        # On remet les boutons à ORANGE, Gardien, pour les 5 nouveaux coupons
        sauvegarder_boutons({"coupon1": "ORANGE", "coupon2": "ORANGE", "coupon3": "ORANGE", "coupon4": "ORANGE", "coupon5": "ORANGE"})

        # On note dans le petit cahier, Gardien, que le cerveau a fait 5 coupons aujourd'hui
        cahier = charger_cahier()
        cahier.append({"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "matchs": f"{A1} vs {B1} + {A2} vs {B2}", "coupons": 5, "ecart1": ecart1, "ecart2": ecart2})
        sauvegarder_cahier(cahier)

        return texte_coupons
    except Exception as e:
        return f"Gardien, le cerveau a eu une erreur, mais je continue : {e}\nEnvoie-moi les équipes encore, ou envoie /fix dans Telegram."

# ========== 7. TRAVAIL AUTO 5h, 12h, 21h - HEURE ABIDJAN ==========
def travail_auto_5h_12h_21h():
    # main.py appelle cerveau.travail_auto_5h_12h_21h() à 5h, 12h, 21h, Gardien.
    try:
        heure = datetime.now().hour
        if heure in [5, 12, 21]:
            memoire = charger_memoire()
            cahier = charger_cahier()
            total_gagnes = memoire.get("gagnes", 0)
            total_perdus = memoire.get("perdus", 0)
            # On met à jour le petit cahier, Gardien, avec le bilan
            cahier.append({"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "auto": f"Bilan {heure}h Abidjan", "gagnes": total_gagnes, "perdus": total_perdus})
            sauvegarder_cahier(cahier)
            print(f"[AUTO {heure}h Abidjan] cerveau : Petit cahier mis à jour. Bilan : {total_gagnes} gagnés, {total_perdus} perdus.")
            return True
        return False
    except Exception as e:
        print(f"cerveau : Erreur travail auto : {e}")
        return False
