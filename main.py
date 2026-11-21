# main.py - KITTRA FOOT MT/FIN - SANS BYBIT - 248 lignes
import os,time,threading,datetime,requests,pandas as pd
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from flask import Flask,request,jsonify
from equipe import duel,infos_equipe,type_dominant,proposer_mt_fin
app=Flask(__name__)

# --- GARDIEN DES CLES : retrouve meme si nom mal ecrit ---
def get_key(noms):
    for n in noms:
        v=os.environ.get(n,"").strip().strip('"').strip("'")
        if v: return v
    return ""
TELEGRAM_TOKEN=get_key(["TELEGRAM_TOKEN","BOT_TOKEN","TOKEN_TELEGRAM","TELEGRAM_TOKEEN"])
TELEGRAM_CHAT_ID=get_key(["TELEGRAM_CHAT_ID","CHAT_ID","TELEGRAM_CHAT"])
API1=get_key(["API_KEY_1","THESPORTSDB_KEY","API_KEY_THESPORTSDB"])
API2=get_key(["API_KEY_2","API_FOOTBALL_KEY","API_FOOTBALL"])
KEYS_OK=bool(TELEGRAM_TOKEN and TELEGRAM_CHAT_ID)

def send_tg(msg):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print(msg); return False
    try:
        url=f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        for i in range(0,len(msg),4000):
            requests.post(url,json={"chat_id":TELEGRAM_CHAT_ID,"text":msg[i:i+4000]},timeout=10)
        return True
    except Exception as e: print(e); return False

def check_keys():
    errs=[]
    if not TELEGRAM_TOKEN or len(TELEGRAM_TOKEN)<10: errs.append("TELEGRAM_TOKEN vide")
    if not TELEGRAM_CHAT_ID: errs.append("TELEGRAM_CHAT_ID vide")
    if not API1: errs.append("API_KEY_1 vide")
    if errs: send_tg("KITTRA - Probleme cles:\n"+"\n".join(errs)); return False
    return True

# --- 10 BASES ---
NOMS={"PSG":"Paris Saint-Germain","Real Madrid":"Real Madrid","Man City":"Manchester City","Inter Milan":"Inter","Wydad":"Wydad Casablanca","ASEC":"ASEC Mimosas","Flamengo":"Flamengo","Al Ahly":"Al Ahly","Inter Miami":"Inter Miami","Stade Abidjan":"Stade d'Abidjan"}
ORIG={"PSG":("Ligue 1 France",88),"Real Madrid":("La Liga",90),"Man City":("Premier League",89),"Inter Milan":("Serie A",86),"Wydad":("Botola Maroc",72),"ASEC":("Ligue 1 Cote d'Ivoire",68),"Flamengo":("Brasileirao",82),"Al Ahly":("Premier League Egypte",76),"Inter Miami":("MLS",74),"Stade Abidjan":("Ligue 1 Cote d'Ivoire",65)}
COEF={"Ligue 1 France":1.0,"La Liga":1.0,"Premier League":1.0,"Serie A":1.0,"Botola Maroc":0.45,"Ligue 1 Cote d'Ivoire":0.35,"Brasileirao":0.85,"Premier League Egypte":0.5,"MLS":0.65}
CACHE={}
def get_id(nom):
    if nom in CACHE: return CACHE[nom]
    try:
        r=requests.get(f"https://www.thesportsdb.com/api/v1/json/{API1}/searchteams.php",params={"t":nom},timeout=15)
        t=r.json().get("teams",[])
        if t: CACHE[nom]=t[0].get("idTeam"); return CACHE[nom]
    except: pass
    return None
def prochains(nom):
    try:
        tid=get_id(nom)
        if not tid: return []
        r=requests.get(f"https://www.thesportsdb.com/api/v1/json/{API1}/eventsnext.php",params={"id":tid},timeout=15)
        return r.json().get("events",[])[:1]
    except: return []
def derniers(nom):
    try:
        tid=get_id(nom)
        if not tid: return ["N"]*5
        r=requests.get(f"https://www.thesportsdb.com/api/v1/json/{API1}/eventslast.php",params={"id":tid},timeout=15)
        ev=r.json().get("results",[])[:5]; res=[]
        for e in ev:
            sh=e.get("intHomeScore"); sa=e.get("intAwayScore")
            if sh is None or sa is None: continue
            sh=int(sh); sa=int(sa); home=(nom in str(e.get("strHomeTeam")))
            res.append("V" if (sh>sa if home else sa>sh) else "N" if sh==sa else "D")
        while len(res)<5: res.append("N")
        return res[:5]
    except: return ["N"]*5
def blesses(nom):
    try:
        if not API2: return {"buteur_present":True,"gardien_present":True}
        h={"x-rapidapi-key":API2,"x-rapidapi-host":"v3.football.api-sports.io"}
        r=requests.get("https://v3.football.api-sports.io/teams",headers=h,params={"name":nom},timeout=15)
        t=r.json().get("response",[])
        if not t: return {"buteur_present":True,"gardien_present":True}
        tid=t[0]["team"]["id"]
        r2=requests.get("https://v3.football.api-sports.io/injuries",headers=h,params={"team":tid,"season":2026},timeout=15)
        inj=r2.json().get("response",[])
        b=any("Forward" in str(i.get("player",{}).get("position","")) for i in inj)
        g=any("Goalkeeper" in str(i.get("player",{}).get("position","")) for i in inj)
        return {"buteur_present":not b,"gardien_present":not g}
    except: return {"buteur_present":True,"gardien_present":True}
def score_final(force,res,coef):
    pts=sum([3 if x=="V" else 1 if x=="N" else 0 for x in res])
    return round(min(force*0.6+pts*2*coef+10,95),1)
def proba(a,b):
    d=a-b
    if d>20: return {"V1":68,"X":20,"V2":12}
    if d>10: return {"V1":58,"X":24,"V2":18}
    if d<-20: return {"V1":12,"X":20,"V2":68}
    if d<-10: return {"V1":18,"X":24,"V2":58}
    return {"V1":32,"X":36,"V2":32}
def info_auto(cle,score,res):
    nom=NOMS.get(cle,cle); bl=blesses(nom); forme=sum([1 for x in res if x=="V"])
    return {"nom":nom,"forme":forme,"buteur_present":bl["buteur_present"],"gardien_present":bl["gardien_present"],"motivation":8 if score>70 else 6,"jours_repos":5,"mt_fin_favorable":forme>=3}

# --- DETECTION + COUPONS SEMAINE + HEURE ABIDJAN ---
def detecter():
    matchs=[]; non=[]
    for cle in NOMS:
        nom=NOMS[cle]; ligue,force=ORIG[cle]; res=derniers(nom); sc=score_final(force,res,COEF.get(ligue,0.5))
        ev=prochains(nom)
        if not ev: non.append(cle); continue
        e=ev[0]; dom=e.get("strHomeTeam",""); ext=e.get("strAwayTeam",""); date=e.get("dateEvent",""); heure=e.get("strTime") or "18:00"
        if nom in dom: adv,domi=ext,True
        else: adv,domi=dom,False
        res2=derniers(adv); sc2=score_final(55+sum([3 if x=="V" else 1 if x=="N" else 0 for x in res2])*2,res2,0.35)
        IA=info_auto(cle,sc,res); IB={"nom":adv,"forme":sum([1 for x in res2 if x=="V"]),"buteur_present":True,"gardien_present":True,"motivation":6,"jours_repos":5,"mt_fin_favorable":False}
        d=duel(IA,IB) if domi else duel(IB,IA)
        sa,sb=(sc,sc2) if domi else (sc2,sc); na,nb=(nom,adv) if domi else (adv,nom)
        pr=proba(sa,sb); ecart=abs(sa-sb)
        # MATCH SERRE : on ne bloque plus, on joue X/X + X/V, mise petite
        serre=ecart<5 or d["ecart"]<=1
        # HEURE ABIDJAN
        try:
            hs=datetime.strptime(f"{date} {heure}","%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("UTC"))
            ha=hs.astimezone(ZoneInfo("Africa/Abidjan"))
            hm=ha.strftime("%H:%M"); hc=(ha-timedelta(minutes=30)).strftime("%H:%M"); dc=ha.strftime("%Y-%m-%d")
        except: hm=heure; hc=heure; dc=date
        matchs.append({"dom":dom,"ext":ext,"date":date,"date_complete":dc,"heure":hm,"heure_conn":hc,"nom_a":na,"nom_b":nb,"score_a":sa,"score_b":sb,"probas":pr,"ecart":ecart,"serre":serre,"duel":d,"groupe":"TOP" if sc>50 else "FLOP"})
    return matchs,non

def formater(matchs,non):
    t=f"ALERTE SEMAINE - {datetime.now(ZoneInfo('Africa/Abidjan')).strftime('%d %b %Y')}\n\n"
    if not matchs: return t+"Aucune de tes 10 bases ne joue cette semaine.\n"
    t+=f"Cette semaine, {len(matchs)} bases jouent :\n\n"
    for i,m in enumerate(matchs,1):
        t+=f"--- MATCH {i} ---\n{m['dom']} vs {m['ext']}\nDate : {m['date']} a {m['heure']} heure Abidjan\n"
        t+=f"DUEL : {m['duel']['A']['nom']} {m['duel']['A']['score']}/6 vs {m['duel']['B']['nom']} {m['duel']['B']['score']}/6\nEcart : {m['duel']['ecart']} => {m['duel']['verdict']}\n"
        t+=f"Score : {m['nom_a']} {m['score_a']} vs {m['nom_b']} {m['score_b']}\nProba : V1 {m['probas']['V1']}% / X {m['probas']['X']}% / V2 {m['probas']['V2']}%\n"
        if m['serre']: t+="⚽ MATCH SERRE - On joue prudemment, mise PETITE\n"
        t+="Coupons MT/FIN :\n"
        for typ,c,p in proposer_mt_fin(m['duel']): t+=f"{typ} : {c} - {p}\n"
        t+=f"Double : {m['nom_a']} ou N\nTriple : {m['nom_a']} / N / {m['nom_b']}\nGroupe {m['groupe']} - Ecart {m['ecart']:.1f}%\n\n====================\n\n"
    if non: t+=f"Sans match : {', '.join(non)}\n"
    t+="\n👉 A TOI DE VALIDER. Le bot propose, toi tu decides."
    return t

def check_changement(dom):
    bl=blesses(dom)
    return "Buteur blesse derniere minute" if not bl["buteur_present"] else "rien"

def envoyer_alertes_jour(matchs):
    auj=datetime.now(ZoneInfo("Africa/Abidjan")).strftime("%Y-%m-%d")
    for c in matchs:
        if c["date_complete"]!=auj: continue
        send_tg(f"👑 AUJOURD'HUI - COUPON SPECIAL\n{c['dom']} vs {c['ext']} a {c['heure']} heure Abidjan\nReste connecte a {c['heure_conn']} heure Abidjan\nCoupon : {proposer_mt_fin(c['duel'])[0][1]}")
        try:
            hc=datetime.strptime(f"{c['date_complete']} {c['heure_conn']}","%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("Africa/Abidjan"))
            sec=(hc-datetime.now(ZoneInfo("Africa/Abidjan"))).total_seconds()
            if sec>0: time.sleep(sec)
        except: pass
        ch=check_changement(c['dom'])
        if ch=="rien":
            mise="MONTANT MOYEN" if not c['serre'] else "MISE PETITE - Match serre"
            send_tg(f"✅ RIEN N'A CHANGE - C'EST FIXE\n{c['dom']} vs {c['ext']} a {c['heure']} heure Abidjan\nMise : {mise}\nJoue {proposer_mt_fin(c['duel'])[0][1]}")
        else: send_tg(f"⚠️ STOP - {ch} | On ne joue pas | {c['dom']} vs {c['ext']}")

# --- WEBHOOK + AUTO-REPARATION ---
@app.route("/webhook",methods=["POST"])
def webhook():
    try:
        data=request.get_json(force=True,silent=True) or {}; msg=data.get("message",{}); txt=msg.get("text","").lower().strip()
        if txt=="/start": send_tg(f"KITTRA en ligne Gardien.\nCles OK ? {KEYS_OK}\nCommandes: /start /status /fix /scan")
        elif txt=="/status": send_tg(f"STATUS\nCles OK: {KEYS_OK}\nTelegram: {'OK' if TELEGRAM_TOKEN else 'MANQUANT'}\nAPI1: {'OK' if API1 else 'MANQUANT'}")
        elif txt=="/fix": send_tg(f"FIX lance. Cles OK ? {check_keys()}")
        elif txt=="/scan": return scan()
        else: send_tg(f"Recu: {txt}\nEssaye /status ou /fix")
        return jsonify({"ok":True}),200
    except Exception as e:
        send_tg(f"Erreur webhook: {e}"); return jsonify({"ok":False}),200
@app.route("/",methods=["GET"])
def home(): return jsonify({"status":"KITTRA en ligne","keys_ok":KEYS_OK})
@app.route("/health",methods=["GET"])
def health(): return jsonify({"alive":True,"keys_ok":KEYS_OK})
@app.route("/scan",methods=["GET","POST"])
def scan():
    try:
        matchs,non=detecter(); txt=formater(matchs,non); send_tg(txt)
        # Alertes jour 30 min avant
        threading.Thread(target=envoyer_alertes_jour,args=(matchs,),daemon=True).start()
        return jsonify({"ok":True,"n":len(matchs)})
    except Exception as e:
        send_tg(f"KITTRA a casse mais je suis vivante !\nErreur: {e}\nJe passe en mode secours. Envoie /fix")
        return jsonify({"ok":False,"mode":"secours"}),200

def scheduler():
    while True:
        try: scan(); time.sleep(6*3600)
        except Exception as e: print(e); time.sleep(300)
if __name__=="__main__":
    check_keys()
    threading.Thread(target=scheduler,daemon=True).start()
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",10000)))