import streamlit as st
import requests as req
import json, os

# 1. PFAD & DATEN
P = r"C:\Users\Patrick\Desktop\App\greenscore_db.json"
DB = P if os.path.exists(os.path.dirname(P)) else "db.json"

def load():
    if os.path.exists(DB):
        try:
            with open(DB, "r", encoding="utf-8") as f:
                d = json.load(f)
                for u in d:
                    if "pts" not in d[u]: d[u]["pts"] = 0
                    if "hist" not in d[u]: d[u]["hist"] = []
                return d
        except: return {}
    return {}

def save(d):
    with open(DB, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=4)

# 2. LOGIN
st.set_page_config(page_title="GS", layout="wide")
data = load()
u = st.sidebar.text_input("Name:").strip()

if not u:
    st.title("🌱 GreenScore")
    if data:
        st.write("Top-Scorer:")
        sd = sorted(data.items(), 
             key=lambda x: x[1].get('pts',0), 
             reverse=True)[:3]
        for k, v in sd: st.write(f"🏆 {k}: {v.get('pts',0)}")
    st.stop()

if u not in data:
    data[u] = {"pts": 0, "hist": []}
    save(data)

pts = data[u].get('pts', 0)
hi = data[u].get('hist', [])

# --- LEVEL ---
if pts < 100: lv, nx, pv = "🌱 Setzling", 100, 0
elif pts < 500: lv, nx, pv = "🌿 Strauch", 500, 100
else: lv, nx, pv = "🌳 Waldmeister", pts, 500

# 3. DASHBOARD
st.title(f"Hi {u}!")
c1, c2, c3 = st.columns(3)
sl = [i.get('s') for i in hi]
q = int((sl.count('A')+sl.count('B'))/len(sl)*100) if sl else 0

c1.metric("Punkte", f"{pts}")
c2.metric("Quote", f"{q}%")
c3.metric("Rang", lv)
if nx > pts: 
    pr = min(max((pts-pv)/(nx-pv), 0.0), 1.0)
    st.progress(pr)

# 4. SCANNER (ULTIMATIVE SUCHE)
st.divider()
code = st.text_input("Barcode:", placeholder="z.B. 4066447344714")
if st.button("🔎 Produkt suchen"):
    if code:
        # Wir nutzen die stabilere v2 Schnittstelle
        c_clean = code.strip()
        url = f"https://world.openfoodfacts.org/api/v2/product/{c_clean}.json"
        headers = {'User-Agent': 'GreenScoreApp/1.0 (Patrick-Test)'}
        
        try:
            with st.spinner('Suche im Netzwerk...'):
                r = req.get(url, headers=headers, timeout=10)
                res = r.json()
                
                # Check ob Produkt existiert (Status 'ok' bei v2)
                if res.get("status") == "ok" or res.get("status") == 1:
                    p = res["product"]
                    n = p.get("product_name", "Unbekanntes Produkt")
                    s = p.get("ecoscore_grade", "n/a").upper()
                    
                    v = 50 if s == "A" else 10
                    data[u]["pts"] += v
                    data[u]["hist"].append({"n": n, "s": s})
                    save(data)
                    st.success(f"{n} gefunden! (+{v} GP)")
                    st.balloons()
                    st.rerun()
                else:
                    st.warning("Produkt nicht in der Welt-Datenbank!")
                    st.session_state.pio = True
        except Exception as e:
            st.error(f"Verbindung fehlgeschlagen: {e}")

# 5. PIONIER
if st.session_state.get('pio'):
    with st.form("p"):
        nn = st.text_input("Produkt Name:")
        ns = st.selectbox("Score",["A","B","C","D","E"])
        if st.form_submit_button("OK"):
            if nn:
                data[u]["pts"] += 100
                data[u]["hist"].append({"n": nn, "s": ns})
                save(data)
                st.session_state.pio = False
                st.rerun()

# 6. LEADERBOARD
st.divider()
lb = sorted(data.items(), 
     key=lambda x: x[1].get('pts', 0), 
     reverse=True)[:5]
if lb:
    cols = st.columns(len(lb))
    for i, (n, d) in enumerate(lb):
        with cols[i]: st.info(f"**{n}**\n\n{d.get('pts',0)} GP")

st.write("🕒 Letzte Scans:")
for it in reversed(hi[-5:]):
    s, n = it.get('s', 'n/a'), it.get('n', '???')
    c = "green" if s in ["A", "B"] else "red"
    st.markdown(f"**:{c}[• {n} ({s})]**")