"""Une LakiDey 5/28 al LakiDey normal.

Desde el 2-dic-2026 LakiDey se vende en dos juegos: "LakiDey" y "lakidey-528"
(LakiDey 5/28). Los dos están dentro del TOTAL de la tienda, pero el flujo de
LakiDey solo trae el primero. El 5/28 llega en su propio archivo
(data/ventas_lakidey528(_prev).json) y este script lo suma al registro LakiDey
de la misma tienda y fecha en data/ventas_lakidey(_prev).json, para que todas
las páginas, bonos y snapshots lo cuenten como un solo LakiDey.

Es idempotente: la parte 5/28 queda en el campo `lakidey_528` y antes de sumar
se quita la de la corrida anterior. Los registros que solo tienen 5/28 llevan
`solo_528: true` y se rehacen en cada corrida.

Uso: python3 scripts/unir_lakidey.py
"""
import json
import os
from collections import defaultdict

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
JUEGO = "LakiDey"


def leer(nombre):
    p = os.path.join(DATA, nombre)
    if not os.path.exists(p):
        return None
    raw = open(p, "rb").read()
    d = json.loads(raw.decode("utf-8-sig"))
    if isinstance(d, list):
        d = {"ventas": d}
    return {"path": p, "bom": raw.startswith(b"\xef\xbb\xbf"), "data": d,
            "arr": d.get("ventas") if "ventas" in d else d.get("body", [])}


def escribir(f):
    s = json.dumps(f["data"], ensure_ascii=False)
    with open(f["path"], "wb") as fh:
        fh.write((b"\xef\xbb\xbf" if f["bom"] else b"") + s.encode("utf-8"))


def num(x):
    x = round(x, 2)
    return int(x) if float(x).is_integer() else x


# Ventas 5/28 por (org_code, fecha), de los dos archivos (mes actual y anterior)
ld528 = defaultdict(float)
nombres = {}
for nombre in ("ventas_lakidey528.json", "ventas_lakidey528_prev.json"):
    f = leer(nombre)
    if not f:
        continue
    for v in f["arr"]:
        if not v.get("fecha"):
            continue
        k = (str(v.get("org_code")), v["fecha"])
        ld528[k] += v.get("total") or 0
        nombres[k] = (v.get("nombre"), v.get("partner"))

for nombre in ("ventas_lakidey.json", "ventas_lakidey_prev.json"):
    f = leer(nombre)
    if not f:
        continue
    # 1) quitar lo sumado en la corrida anterior
    arr = []
    for v in f["arr"]:
        if v.get("solo_528"):
            continue
        if "lakidey_528" in v:
            v["total"] = num((v.get("total") or 0) - (v.pop("lakidey_528") or 0))
        arr.append(v)
    meses = {v["fecha"][:7] for v in arr if v.get("fecha")}
    # 2) sumar el 5/28 de las fechas de los meses de este archivo
    idx = {}
    for v in arr:
        if v.get("tipo_juego") == JUEGO and v.get("fecha"):
            idx.setdefault((str(v.get("org_code")), v["fecha"]), v)
    tipo_org = type(arr[0]["org_code"]) if arr else str
    sumado, nuevos = 0.0, 0
    for (org, fecha), monto in sorted(ld528.items()):
        if fecha[:7] not in meses or not monto:
            continue
        v = idx.get((org, fecha))
        if v is None:
            nom, partner = nombres[(org, fecha)]
            v = {"org_code": tipo_org(org), "nombre": nom, "total": 0, "tipo_juego": JUEGO,
                 "fecha": fecha, "partner": partner, "solo_528": True}
            arr.append(v)
            nuevos += 1
        v["total"] = num((v.get("total") or 0) + monto)
        v["lakidey_528"] = num(monto)
        sumado += monto
    if "ventas" in f["data"]:
        f["data"]["ventas"] = arr
    else:
        f["data"]["body"] = arr
    escribir(f)
    print(f"{nombre}: +S/ {sumado:,.0f} de LakiDey 5/28 ({nuevos} registros solo 5/28)")
