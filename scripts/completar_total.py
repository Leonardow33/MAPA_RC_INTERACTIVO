"""Respaldo del TOTAL por tienda y día cuando el flujo de ventas_mes se atrasa.

El TOTAL de la tienda sale de data/ventas_mes(_prev).json y lo genera un flujo
de Power Automate distinto al de los juegos. El 23-dic-2026 ese flujo se quedó
congelado de 02:00 a 19:20 de Lima: el día 23 llegó casi vacío y las páginas
mostraron "Hoy S/ 0", mientras los archivos de juegos sí se actualizaban.

Con Revancha incluida, el TOTAL es igual a la suma de los juegos de los 6
archivos (loteria, raspes, lakidey ya unido con el 5/28, turbito y revancha),
salvo diferencias chicas y normales por tienda: la promo PozoPower entre el BI
de Tambo y el nuestro (múltiplos de S/ 3), TOTAL negativos de Retabet, o los
días corregidos a mano al cerrar el mes. Esas NO se tocan.

Solo se actúa en un día ATRASADO: entre los últimos DIAS_VENTANA días, uno en
que el TOTAL de todas las tiendas suma claramente menos que los juegos (más de
UMBRAL_PCT y más de UMBRAL_SOLES). En ese día, para cada tienda:

    TOTAL = max(TOTAL del flujo, suma de juegos)

- La tienda que ya tenía su TOTAL al día no cambia.
- La que lo tenía atrasado toma la suma de juegos (campo `total_bi` = el TOTAL
  original). Si la tienda-día no tenía TOTAL, se crea con `solo_juegos: true`.
- Si en vez del TOTAL se atrasa un archivo de juegos, la suma queda por debajo
  y el día no se marca como atrasado.

Es idempotente: antes de calcular se restaura `total_bi` y se quitan los
registros `solo_juegos`. Va después de unir_lakidey.py (LakiDey con 5/28) y
antes de tambo_bi.py, que en los días cerrados de Tambo pone el TOTAL de su BI.

Uso: python3 scripts/completar_total.py
"""
import json
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
JUEGOS = ("ventas_loteria", "ventas_raspes", "ventas_lakidey", "ventas_turbito", "ventas_revancha")
TOL = 0.01
DIAS_VENTANA = 7       # hoy y los 6 días anteriores (hora de Lima)
UMBRAL_PCT = 0.03      # el día cuenta como atrasado si al TOTAL le falta más del 3%
UMBRAL_SOLES = 100     # ... y más de S/ 100 frente a la suma de juegos

HOY = (datetime.now(timezone.utc) - timedelta(hours=5)).date()
DESDE = (HOY - timedelta(days=DIAS_VENTANA - 1)).isoformat()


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


# Venta por (org_code, fecha, juego). Dentro de un archivo se suma; entre el
# archivo del mes y su _prev se toma el mayor, para no contar dos veces un mes
# que esté en los dos (pasa con los raspes cuando su flujo se congela).
por_juego = defaultdict(float)
info = {}
for base in JUEGOS:
    for suf in ("", "_prev"):
        f = leer(base + suf + ".json")
        if not f:
            continue
        local = defaultdict(float)
        for v in f["arr"]:
            if not v.get("fecha") or v.get("tipo_juego") == "TOTAL":
                continue
            k = (str(v.get("org_code")), v["fecha"])
            local[k + (base, v.get("tipo_juego"))] += v.get("total") or 0
            if v.get("total"):
                info.setdefault(k, (v.get("nombre"), v.get("partner")))
        for k, monto in local.items():
            por_juego[k] = max(por_juego[k], monto)

suma = defaultdict(float)
for (org, fecha, _base, _juego), monto in por_juego.items():
    suma[(org, fecha)] += monto

for nombre in ("ventas_mes.json", "ventas_mes_prev.json"):
    f = leer(nombre)
    if not f:
        continue
    # 1) deshacer la corrida anterior
    arr, restaurados = [], 0
    for v in f["arr"]:
        if v.get("solo_juegos"):
            restaurados += 1
            continue
        if "total_bi" in v:
            v["total"] = v.pop("total_bi")
            restaurados += 1
        arr.append(v)
    meses = {v["fecha"][:7] for v in arr if v.get("fecha")}
    idx = {}
    for v in arr:
        if v.get("tipo_juego") == "TOTAL" and v.get("fecha"):
            idx.setdefault((str(v.get("org_code")), v["fecha"]), v)
    tipo_org = type(arr[0]["org_code"]) if arr else str
    # 2) días atrasados: el TOTAL de todas las tiendas queda claramente debajo de los juegos
    tot_flujo, tot_juegos = defaultdict(float), defaultdict(float)
    for (org, fecha), v in idx.items():
        tot_flujo[fecha] += v.get("total") or 0
    for (org, fecha), s in suma.items():
        tot_juegos[fecha] += s
    atrasados = set()
    for fecha, tj in tot_juegos.items():
        if fecha[:7] not in meses or fecha < DESDE:
            continue
        falta = tj - tot_flujo[fecha]
        if falta > UMBRAL_SOLES and falta > UMBRAL_PCT * tj:
            atrasados.add(fecha)
            print(f"⚠ {nombre} {fecha}: TOTAL atrasado (flujo S/ {tot_flujo[fecha]:,.0f} vs juegos "
                  f"S/ {tj:,.0f}): se completa con la suma de juegos. Revisar el flujo de ventas_mes.")
    # 3) en esos días, TOTAL = max(TOTAL, suma de juegos) por tienda
    subido, por_fecha, nuevos = 0.0, defaultdict(lambda: [0, 0.0]), 0
    for (org, fecha), s in sorted(suma.items()):
        if fecha not in atrasados or s <= TOL:
            continue
        v = idx.get((org, fecha))
        actual = (v.get("total") or 0) if v else 0
        if s - actual <= TOL:
            continue
        if v is None:
            nom, partner = info.get((org, fecha), (None, None))
            v = {"org_code": tipo_org(org), "nombre": nom, "total": 0, "tipo_juego": "TOTAL",
                 "fecha": fecha, "partner": partner, "solo_juegos": True}
            arr.append(v)
            nuevos += 1
        else:
            v["total_bi"] = v.get("total") or 0
        v["total"] = num(s)
        subido += s - actual
        por_fecha[fecha][0] += 1
        por_fecha[fecha][1] += s - actual
    if not atrasados and not restaurados:
        print(f"{nombre}: TOTAL al día (últimos {DIAS_VENTANA} días), sin cambios")
        continue
    if "ventas" in f["data"]:
        f["data"]["ventas"] = arr
    else:
        f["data"]["body"] = arr
    escribir(f)
    if not atrasados:
        print(f"{nombre}: TOTAL al día; se deshizo el respaldo anterior en {restaurados} registros")
        continue
    print(f"{nombre}: TOTAL completado con la suma de juegos en "
          f"{sum(n for n, _ in por_fecha.values())} tienda-días (+S/ {subido:,.2f}, {nuevos} sin TOTAL)")
    for fecha, (n, s) in sorted(por_fecha.items()):
        print(f"  {fecha}: {n} tiendas, +S/ {s:,.2f}")
