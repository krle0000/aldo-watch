#!/usr/bin/env python3
"""Aldo BRUNETTE LEA SMOOTH (bijela) - javlja mailom kad se pojavi vel. 37, 37.5 ili 38."""
import json, os, re, smtplib, ssl, sys, urllib.request
from email.message import EmailMessage

PRODUCT_URL = "https://www.aldoshoes.com.hr/Proizvod/brunette-lea-smooth/23124/"
URLS = [PRODUCT_URL, "https://www.aldoshoes.com.hr/Proizvod/brunette-lea-smooth/23128/"]
WANTED = {"37", "37.5", "38"}
STATE = "state.json"

def norm(v):
    s = str(v).strip().replace(",", ".")
    return s[:-2] if s.endswith(".0") else s

def available():
    last_err = None
    for u in URLS:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Macintosh)"})
            html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
            i = html.index("var Model = ")
            line = html[i + 12: html.index("\n", i)].strip().rstrip(";")
            model = json.loads(line)
            out = set()
            for p in model["SizeProds"]:
                a = next((x for x in p.get("Attributes") or [] if x.get("Code") == "Size" or x.get("Name") == "Size"), None)
                if not a or not a.get("AttributeValue"):
                    continue
                s = norm(a["AttributeValue"].get("Value") or a["AttributeValue"].get("Name"))
                if s in WANTED and (p.get("Stock", 0) > 0 or p.get("StockSum", 0) > 0) and p.get("Enabled", True):
                    out.add(s)
            return sorted(out, key=float)
        except Exception as e:
            last_err = f"{u}: {e}"
    raise RuntimeError(last_err)

def send(subject, body):
    user, pw, to = os.environ["GMAIL_USER"], os.environ["GMAIL_APP_PASSWORD"], os.environ["MAIL_TO"]
    m = EmailMessage(); m["From"] = user; m["To"] = to; m["Subject"] = subject; m.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as s:
        s.login(user, pw); s.send_message(m)

def main():
    state = json.load(open(STATE)) if os.path.exists(STATE) else {"notified": [], "fails": 0}
    if os.environ.get("TEST_MAIL") == "1":
        send("Aldo praćenje – test", f"Test: praćenje bijelih BRUNETTE LEA SMOOTH (vel. 37/37.5/38) radi.\n\n{PRODUCT_URL}")
    try:
        avail = available()
    except Exception as e:
        state["fails"] = state.get("fails", 0) + 1
        print("FAIL", e)
        if state["fails"] == 96:  # ~24 h uzastopnih grešaka
            send("Aldo praćenje: stranica se ne može očitati",
                 f"Praćenje ne uspijeva već ~24 h. Možda je proizvod uklonjen.\n{PRODUCT_URL}\n\n{e}")
        json.dump(state, open(STATE, "w"))
        return
    state["fails"] = 0
    new = [s for s in avail if s not in state.get("notified", [])]
    print("na stanju (tražene):", avail, "nove:", new)
    if new:
        lst = ", ".join(new)
        send(f"Aldo BRUNETTE LEA SMOOTH (bijela) – vel. {lst} ponovno u prodaji",
             f"Bijele Aldo BRUNETTE LEA SMOOTH su ponovno dostupne u veličini: {lst}\n\n{PRODUCT_URL}")
    state["notified"] = avail  # rasprodane se brišu, pa se javi opet kad se vrate
    json.dump(state, open(STATE, "w"))

if __name__ == "__main__":
    main()
