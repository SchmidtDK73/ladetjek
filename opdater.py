#!/usr/bin/env python3
"""Henter elpriser og nettariffer til Ladetjek og skriver priser.json. Brug: opdater.py <mappe>
Kilde: Energi Data Service (åbne data). Stopper med fejl uden at skrive noget, hvis tallene ikke ser rigtige ud."""
import collections, datetime as D, json, os, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://api.energidataservice.dk/dataset/"
# navn, GLN, priskoder for almindelige boliger (C-kunder), elprisområde
# "A+B" = A plus tillæg/rabat B. "A|B" = B bruges de dage, hvor A ikke findes (koden er skiftet undervejs).
NET = [("N1", "5790001089030", "CD", "DK1"), ("Cerius", "5790000705184", "30TR_C_ET+30RE_C_ET", "DK2"),
       ("Dinel", "5790000610099", "TCL<100_02", "DK1"), ("Elektrus", "5790000836239", "6000091", "DK2"),
       ("Elinord", "5790001095277", "43300", "DK1"), ("Elnet Midt", "5790001100520", "T3001", "DK1"),
       ("Elværk (netområde 331)", "5790000681358", "5NCFF+5RCFF", "DK1"), ("FLOW Elnet", "5790000392551", "FE1 NT-01", "DK1"),
       ("Forsyning Elnet", "5790001088309", "STR-NT-03+STR-NT-02", "DK1"), ("Grindsted Elnet", "5790000681105", "GEV-NT-01", "DK1"),
       ("Hammel Elforsyning", "5790001090166", "C-Tarif", "DK1"), ("Hjerting", "5790001095376", "C-Tarif", "DK1"),
       ("Hurup Elværk", "5790000610839", "HEV-NT-01T", "DK1"), ("Ikast El Net", "5790000682102", "IEV-NT-01", "DK1"),
       ("Kimbrer Elnet", "5790001095239", "C-Tarif", "DK1"), ("Konstant", "5790000704842", "C_FBTNTR_B+C_FBTNTR_R|151-NT01T+151-NRA04T", "DK1"),
       ("L-Net", "5790001090111", "3000", "DK1"), ("Læsø Elnet", "5790001103460", "43100+43200", "DK1"),
       ("Midtfyns Elforsyning", "5790001089023", "TNT15000", "DK1"), ("NOE Net", "5790000395620", "30030", "DK1"),
       ("Nord Energi Net", "5790000610877", "TAC", "DK1"), ("Radius", "5790000705689", "DT_C_01", "DK2"),
       ("RAH Net", "5790000681327", "RAH-C", "DK1"), ("Ravdex", "5790000836727", "NT-C", "DK1"),
       ("Sunds Net", "5790001095444", "SEF-NT-05+SEF-NT-05R", "DK1"), ("Tarm Elværk", "5790000706419", "TEV-NT-01T", "DK1"),
       ("TREFOR El-net", "5790000392261", "C", "DK1"), ("TREFOR El-net Øst (Bornholm)", "5790000706686", "46", "DK2"),
       ("Veksel (Langeland)", "5790001088217", "NT-01", "DK1"), ("Vores Elnet", "5790000610976", "TNT1009", "DK1"),
       ("Zeanet (Slagelse)", "5790001089375", "43110", "DK2"), ("Aal El-Net", "5790001095451", "AAL-NT-05", "DK1")]
FASTE = ("40000", "41000", "EA-001")  # Energinets to tariffer og elafgiften


def hent(ds, **q):
    for i in range(6):
        try:
            with urllib.request.urlopen(API + ds + "?" + urllib.parse.urlencode(q), timeout=90) as r:
                return json.load(r)["records"]
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == 5: raise
            time.sleep(12)


def perioder(recs, koder, fra, til):
    """Prisen dag for dag, lagt sammen til perioder: [fra, til, 24 timepriser i øre]"""
    kat = collections.defaultdict(list)
    for r in recs:
        p = [r.get(f"Price{i + 1}") for i in range(24)]
        kat[r["ChargeTypeCode"]].append((r["ValidFrom"][:10], (r["ValidTo"] or "9999-12-31")[:10], [100 * (x if x is not None else p[0]) for x in p]))
    paa = lambda k, d: next((p for a, b, p in kat[k] if a <= d < b), None)
    ud, dag = [], fra
    while dag < til:
        d, dag = str(dag), dag + D.timedelta(days=1)
        for gruppe in koder.split("|"):
            v = [paa(k, d) for k in gruppe.split("+")]
            if v[0] is None: continue
            p = [round(sum(x), 2) for x in zip(*(x for x in v if x))]
            if ud and ud[-1][2] == p and ud[-1][1] == d: ud[-1][1] = str(dag)
            else: ud.append([d, str(dag), p])
            break
    return ud


def main(mappe):
    nu = D.datetime.now(D.timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    t0 = nu.replace(hour=0) - D.timedelta(days=425); fra, til = t0.date(), (nu + D.timedelta(days=30)).date()
    pr = collections.defaultdict(list)
    for r in hent("DayAheadPrices", start=(t0 - D.timedelta(days=1)).strftime("%Y-%m-%dT00:00"), end=(nu + D.timedelta(days=3)).strftime("%Y-%m-%dT00:00"),
                  filter=json.dumps({"PriceArea": ["DK1", "DK2"]}), columns="TimeUTC,PriceArea,DayAheadPriceDKK", limit=0):
        if r["DayAheadPriceDKK"] is not None: pr[r["PriceArea"], r["TimeUTC"][:13]].append(r["DayAheadPriceDKK"])
    sidst = max(D.datetime.strptime(k[1], "%Y-%m-%dT%H") for k in pr)
    timer = [(t0 + D.timedelta(hours=i)).strftime("%Y-%m-%dT%H") for i in range(int((sidst - t0).total_seconds() // 3600) + 1)]
    spot = {o: [round(sum(v) / len(v) / 10, 1) if (v := pr.get((o, t))) else None for t in timer] for o in ("DK1", "DK2")}
    if sidst < nu: raise SystemExit("Spotpriserne er for gamle")
    for o, l in spot.items():
        if l.count(None) > 48: raise SystemExit(f"For mange huller i spotpriserne for {o}: {l.count(None)}")

    felter = "GLN_Number,ChargeTypeCode,ValidFrom,ValidTo," + ",".join(f"Price{i}" for i in range(1, 25))
    alle = hent("DatahubPricelist", start="2020-01-01", columns=felter, limit=0,
                filter=json.dumps({"ChargeType": ["D03"], "GLN_Number": sorted({n[1] for n in NET} | {"5790000432752"}),
                                   "ChargeTypeCode": sorted({k for n in NET for k in n[2].replace("|", "+").split("+")} | set(FASTE))}))
    find = lambda gln, kode: perioder([r for r in alle if r["GLN_Number"] == gln], kode, fra, til)
    dag, net = nu.strftime("%Y-%m-%d"), []
    for navn, gln, kode, omr in NET:
        p = find(gln, kode)
        if any(a <= dag < b for a, b, _ in p): net.append([navn, omr, p])
        else: print("Udeladt, ingen gyldig pris i dag:", navn)
    faste = [[[a, b, p[0]] for a, b, p in find("5790000432752", k)] for k in FASTE]
    if len(net) < 25 or not net[0][0] == "N1": raise SystemExit(f"Kun {len(net)} netselskaber")
    if not all(any(a <= dag < b for a, b, _ in f) for f in faste): raise SystemExit("Afgifter mangler")
    d = {"t0": int(t0.replace(tzinfo=D.timezone.utc).timestamp()), "spot": spot, "net": net, "faste": faste}
    sti = os.path.join(mappe, "priser.json")
    with open(sti + ".ny", "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(json.dumps(k) + ":" + json.dumps(v, ensure_ascii=False, separators=(",", ":")) for k, v in d.items()) + "}")
    os.replace(sti + ".ny", sti)
    print(f"OK: {len(net)} netselskaber, priser til {sidst:%Y-%m-%d %H} UTC, {os.path.getsize(sti) // 1024} KB")


main(sys.argv[1] if len(sys.argv) > 1 else ".")
