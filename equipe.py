# equipe.py - Duel + MT/FIN
def duel(A,B):
    sA=min(A.get("forme",0),3)+(2 if A.get("motivation",6)>=8 else 1)+(1 if A.get("buteur_present") and A.get("gardien_present") else 0)
    sB=min(B.get("forme",0),3)+(2 if B.get("motivation",6)>=8 else 1)+(1 if B.get("buteur_present") and B.get("gardien_present") else 0)
    sA=min(sA,6); sB=min(sB,6)
    ecart=abs(sA-sB)
    verdict=f"{A['nom']} favori" if sA>sB+1 else f"{B['nom']} favori" if sB>sA+1 else "Match serre"
    return {"ecart":ecart,"verdict":verdict,"A":{"nom":A["nom"],"score":sA},"B":{"nom":B["nom"],"score":sB},"A_full":A,"B_full":B}

def type_dominant(l):
    return max(set(l),key=l.count) if l else "X/X"

def infos_equipe(nom,db):
    r=db[db['equipe']==nom]
    return None if r.empty else r.iloc[0]

def proposer_mt_fin(d):
    e=d["ecart"]; A=d["A_full"]; B=d["B_full"]
    if e>=2:
        return [("SAFE","X/V1",f"{B['nom']} defend 1ere, {A['nom']} pousse 2e"),("MOYEN","V1/V1",f"Si {A['nom']} marque vite"),("A EVITER","V2/V1","Rare")]
    if e==1:
        return [("SAFE","X/X","Match serre, nul probable"),("MOYEN","X/V1","Favori se reveille 2e")]
    # MATCH SERRE - NOUVELLE REGLE : X/X + X/V, mise petite
    return [("SAFE","X/X","Match serre, finit souvent nul"),("MOYEN","X/V1" if A["nom"]==d["A"]["nom"] else "X/V2","Nul mi-temps, favori gagne fin")]