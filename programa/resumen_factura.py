# -*- coding: utf-8 -*-
"""
Resumen de factura para el cliente - Efika Ingenieria
=====================================================

Informe de UNA pagina, en lenguaje sencillo, que compara la factura real de la
distribuidora con lo que midio el sistema fotovoltaico en el mismo periodo de facturacion.
Modelo aprobado: informes/dany_brito_casa/Resumen_Factura_Casa_Dany_Brito_Nov_2026.pdf

Uso:
  1) Datos del sistema para el periodo de la factura (Deye Cloud):
       python resumen_factura.py datos --planta "Dany Brito (Casa)" --desde 2026-10-22 --hasta 2026-11-22
  2) Crear informes/<slug>/resumen.json (ver informes/dany_brito_casa/resumen.json)
  3) Generar el PDF:
       python resumen_factura.py pdf ../informes/<slug>
"""

import argparse
import configparser
import datetime as dt
import json
import os
import sys

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

AQUI = os.path.dirname(os.path.abspath(__file__))
REC = os.path.join(AQUI, "recursos")
sys.path.insert(0, AQUI)
import informes_clientes as ic  # noqa: E402

AZUL, AMARILLO, GRIS, VERDE, ROJO = (colors.HexColor(c) for c in
                                     ("#114d80", "#ffc000", "#6b7280", "#2e9e4f", "#d23c3c"))
AZULC, LINEA, FONDO = colors.HexColor("#7ea6cc"), colors.HexColor("#d1d5db"), colors.HexColor("#f4f7fb")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
A = letter[0] - 1.5 * inch


def P(n, **k):
    return ParagraphStyle(n, **k)


ST = {
    "t": P("t", fontName="Helvetica-Bold", fontSize=19, textColor=AZUL, leading=23),
    "s": P("s", fontName="Helvetica", fontSize=10, textColor=GRIS, leading=13),
    "h": P("h", fontName="Helvetica-Bold", fontSize=13.5, textColor=AZUL, leading=17, spaceBefore=7, spaceAfter=3),
    "p": P("p", fontName="Helvetica", fontSize=10, leading=13.2, spaceAfter=3),
    "pb": P("pb", fontName="Helvetica-Bold", fontSize=11.5, textColor=AZUL, leading=15),
    "kl": P("kl", fontName="Helvetica", fontSize=9, textColor=GRIS, leading=11, alignment=1),
    "c": P("c", fontName="Helvetica", fontSize=11.5, leading=15.5, textColor=colors.white),
}


def n1(v):
    return f"{v:,.1f}"


# ------------------------------------------------------------------ piezas del PDF
def marco(mes):
    def f(c, doc):
        c.saveState()
        w, h = letter
        c.drawImage(os.path.join(REC, "rayo_tenue.png"), w - 3.3 * inch, 0.75 * inch, 3.0 * inch, 3.7 * inch, mask="auto")
        c.drawImage(os.path.join(REC, "logo_efika.png"), 0.75 * inch, h - 1.05 * inch, 1.65 * inch, 0.77 * inch, mask="auto")
        c.setFont("Helvetica-Bold", 9.5); c.setFillColor(AZUL)
        c.drawRightString(w - 0.75 * inch, h - 0.62 * inch, "Resumen de su sistema solar")
        c.setFont("Helvetica", 8.5); c.setFillColor(GRIS)
        c.drawRightString(w - 0.75 * inch, h - 0.78 * inch, mes)
        c.setStrokeColor(AMARILLO); c.setLineWidth(2)
        c.line(0.75 * inch, h - 1.15 * inch, w - 0.75 * inch, h - 1.15 * inch)
        c.setStrokeColor(AZUL); c.setLineWidth(0.6)
        c.line(0.75 * inch, 0.62 * inch, w - 0.75 * inch, 0.62 * inch)
        c.setFont("Helvetica", 8); c.setFillColor(AZUL)
        c.drawCentredString(w / 2, 0.45 * inch, "Éfika Ingeniería SRL · RNC 1-32-08706-2 · Santiago, RD · "
                            "809-581-5992 / 809-972-6625 / 809-924-4525 · info@efika.com.do")
        c.restoreState()
    return f


def tarjetas(items):
    vals = [Paragraph(v, P("kv", fontName="Helvetica-Bold", fontSize=18, textColor=col, leading=22, alignment=1))
            for v, _, col in items]
    t = Table([vals, [Paragraph(l, ST["kl"]) for _, l, _ in items]], colWidths=[A / len(items)] * len(items))
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FONDO), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, 0), 4), ("BOTTOMPADDING", (0, 1), (-1, 1), 5)] +
                          [("LINEABOVE", (i, 0), (i, 0), 3, items[i][2]) for i in range(len(items))] +
                          [("BOX", (i, 0), (i, 1), 0.6, LINEA) for i in range(len(items))]))
    return t


def barras(sin, con):
    d = Drawing(A, 54)
    ancho = A - 200
    for i, (lab, v, col) in enumerate([("Sin paneles (estimado)", sin, GRIS), ("Su factura real", con, VERDE)]):
        y = 29 - i * 27
        w = ancho * v / max(sin, con)
        d.add(String(0, y + 7, lab, fontName="Helvetica-Bold", fontSize=10.5, fillColor=AZUL))
        d.add(Rect(125, y, w, 19, fillColor=col, strokeColor=None))
        d.add(String(125 + w + 8, y + 7, f"RD${v:,.0f}", fontName="Helvetica-Bold", fontSize=12, fillColor=AZUL))
    return d


def historico(hist):
    """hist: lista de {mes, facturado, real?, instalacion?}. Antes de la instalacion = azul claro."""
    H, base, alto = 104, 14, 58
    d = Drawing(A, H)
    n = len(hist)
    paso = A / n
    mx = max(max(h["facturado"], h.get("real") or 0) for h in hist)
    inst = next((i for i, h in enumerate(hist) if h.get("instalacion")), n)
    d.add(Line(0, base, A, base, strokeColor=LINEA, strokeWidth=0.8))

    def barra(x, bw, v, col):
        h = alto * v / mx
        d.add(Rect(x, base, bw, h, fillColor=col, strokeColor=None))
        d.add(String(x + bw / 2, base + h + 3, f"{v:,.0f}", fontName="Helvetica-Bold", fontSize=7.5,
                     fillColor=AZUL, textAnchor="middle"))

    for i, h in enumerate(hist):
        col = AMARILLO if i == inst else (AZULC if i < inst else AZUL)
        if h.get("real"):
            bw = paso * 0.44
            x0 = i * paso + paso * 0.05
            barra(x0, bw, h["facturado"], col)
            barra(x0 + bw + paso * 0.02, bw, h["real"], ROJO)
        else:
            bw = paso * 0.62
            barra(i * paso + (paso - bw) / 2, bw, h["facturado"], col)
        d.add(String(i * paso + paso / 2, base - 11, h["mes"], fontName="Helvetica", fontSize=8,
                     fillColor=GRIS, textAnchor="middle"))
    ley = [(AZULC, "Facturado antes de los paneles"), (AMARILLO, "Instalación"), (AZUL, "Facturado con paneles"),
           (ROJO, "Consumo real (medido por su sistema)")]
    x = 0
    for col, t in ley:
        d.add(Rect(x, H - 10, 9, 9, fillColor=col, strokeColor=None))
        d.add(String(x + 13, H - 9, t, fontName="Helvetica", fontSize=8.3, fillColor=GRIS))
        x += 22 + len(t) * 4.2
    return d


def tabla(filas):
    t = Table([[Paragraph(a, ST["p"] if i < len(filas) - 1 else ST["pb"]), b] for i, (a, b) in enumerate(filas)],
              colWidths=[A * 0.76, A * 0.24])
    t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 11), ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINEA),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                           ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 12),
                           ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e7eef6")),
                           ("TEXTCOLOR", (0, -1), (-1, -1), AZUL)]))
    return t


def comparacion(filas):
    st = P("cc", fontName="Helvetica", fontSize=10, leading=12.5)
    t = Table([[Paragraph(a, st), b, cc] for a, b, cc in filas], colWidths=[A * 0.40, A * 0.30, A * 0.30])
    t.setStyle(TableStyle([("FONT", (1, 1), (-1, -1), "Helvetica", 10.5), ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINEA),
                           ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                           ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 10), ("TEXTCOLOR", (1, 0), (1, -1), ROJO),
                           ("TEXTCOLOR", (2, 0), (2, -1), VERDE),
                           ("FONT", (1, -1), (-1, -1), "Helvetica-Bold", 12),
                           ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e7eef6"))]))
    return t


def anexo(ax):
    """Pagina extra con un cuadro mes a mes. ax: {titulo, intro, columnas, filas, total?, rojo_negativos: [i], notas}."""
    cols = ax["columnas"]
    sth = P("ah", fontName="Helvetica-Bold", fontSize=7.6, leading=9, textColor=colors.white, alignment=1)
    std = P("ad", fontName="Helvetica", fontSize=8, leading=9.5, alignment=1)
    rojos = set(ax.get("rojo_negativos", []))

    def celda(v, j, negrita=False):
        if isinstance(v, (int, float)):
            txt = f"{v:,.0f}"
            if j in rojos and v < 0:
                txt = f"<font color='#d23c3c'>{txt}</font>"
        else:
            txt = str(v)
        return Paragraph(f"<b>{txt}</b>" if negrita else txt, std)

    datos = [[Paragraph(h, sth) for h in cols]] + [[celda(v, j) for j, v in enumerate(f)] for f in ax["filas"]]
    if ax.get("total"):
        datos.append([celda(v, j, True) for j, v in enumerate(ax["total"])])
    anchos = ax.get("anchos") or [A / len(cols)] * len(cols)
    t = Table(datos, colWidths=[A * w for w in anchos] if ax.get("anchos") else anchos, repeatRows=1)
    est = [("BACKGROUND", (0, 0), (-1, 0), AZUL), ("GRID", (0, 0), (-1, -1), 0.4, LINEA),
           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
           ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FONDO])]
    if ax.get("total"):
        est.append(("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e7eef6")))
    t.setStyle(TableStyle(est))
    out = [Paragraph(ax["titulo"], ST["t"])]
    if ax.get("intro"):
        out += [Spacer(1, 4), Paragraph(ax["intro"], ST["p"])]
    out += [Spacer(1, 6), t, Spacer(1, 8)]
    for n in ax.get("notas", []):
        out.append(Paragraph(n, ST["p"]))
    return out


def conclusion(texto):
    rayo = Image(os.path.join(REC, "rayo_amarillo.png"), width=0.42 * inch, height=0.5 * inch)
    t = Table([[rayo, Paragraph(texto, ST["c"])]], colWidths=[0.65 * inch, A - 0.65 * inch])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), AZUL), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("ALIGN", (0, 0), (0, 0), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 7),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("LEFTPADDING", (1, 0), (1, 0), 2),
                           ("RIGHTPADDING", (1, 0), (1, 0), 12)]))
    return t


# ------------------------------------------------------------------ informe
def tarifa(nombre):
    cfg = configparser.ConfigParser()
    cfg.read(os.path.join(AQUI, "config.ini"), encoding="utf-8")
    sec = "tarifa:" + nombre
    if not cfg.has_section(sec):
        sys.exit(f"La tarifa {nombre} no está en config.ini")
    return ic.Tarifa(nombre, cfg[sec])


def generar(carpeta):
    c = json.load(open(os.path.join(carpeta, "resumen.json"), encoding="utf-8"))
    s_, f = c["sistema"], c["factura"]
    dist = c.get("distribuidora", "Edenorte")
    neto = s_["red"] - s_["iny"]
    sin = tarifa(c["tarifa"]).factura(s_["cons"])
    lug = c["lugar"].lower()
    su = "su " + (lug if c["lugar"].istitle() else c["lugar"])
    hist = c["historico"]

    notas = c.get("notas")
    if notas is None:
        notas = []
        mes_num, anio = c["mes_numero"], c["anio"]
        hace_un_anio = hist[0]["facturado"] if len(hist) == 13 else None
        if hace_un_anio:
            mas = s_["cons"] > hace_un_anio
            notas.append(f"<b>Está consumiendo {'más' if mas else 'menos'} que el año pasado:</b> este mes usó "
                         f"{s_['cons']:,.0f} kWh; en {MESES[mes_num - 1]} {anio - 1} usó {hace_un_anio:,} kWh.")

    parecido = abs(f["kwh"] - neto) <= 0.25 * max(neto, 1)
    mn = f.get("medicion_neta", True)
    if mn:
        tercera = (f"{n1(neto)} kWh", f"Diferencia: esto es lo que<br/>{dist} le cobra", AZUL)
        texto_fac = c.get("texto_factura") or (
            f"Su factura llegó en <b>RD${f['total']:,.2f}</b>. El contador de {dist} marcó una diferencia de "
            f"{f['kwh']:,} kWh, muy parecida a la que midió su sistema ({n1(neto)} kWh). Esto es lo que le cobraron:"
            if parecido else
            f"Su factura llegó en <b>RD${f['total']:,.2f}</b>. El contador de {dist} marcó una diferencia de "
            f"{f['kwh']:,} kWh; su sistema midió {n1(neto)} kWh. Esto es lo que le cobraron:")
        txt_energia = f"Energía: {f['kwh']:,} kWh (la diferencia entre lo que tomó y lo que envió)"
    else:
        tercera = (f"{n1(neto)} kWh", f"Lo que debería cobrarle<br/>{dist} (la diferencia)", AZUL)
        texto_fac = c.get("texto_factura") or (
            f"Su factura llegó en <b>RD${f['total']:,.2f}</b>. {dist} le cobró {f['kwh']:,} kWh <b>sin descontarle</b> lo que "
            f"sus paneles enviaron: la medición neta aún no está aplicada. Debió cobrarle solo la diferencia ({n1(neto)} kWh).")
    s = [Paragraph("Su factura de luz de este mes", ST["t"]),
         Paragraph(f"{c['cliente']} · {c['lugar']} (contrato {dist} {c['contrato']}) · {c['periodo']}", ST["s"]),
         Spacer(1, 5),
         tarjetas([(f"{s_['gen']:,.0f} kWh", "Energía que produjeron<br/>sus paneles", VERDE),
                   (f"{s_['cons']:,.0f} kWh", f"Energía que usó<br/>{su}", ROJO),
                   (f"{s_['gen'] / s_['cons'] * 100:.0f}%", "De su consumo lo<br/>cubrieron los paneles", AZUL)]),
         Spacer(1, 4),
         tarjetas([(f"{n1(s_['iny'])} kWh", f"Energía que sus paneles<br/>enviaron a {dist}", VERDE),
                   (f"{n1(s_['red'])} kWh", f"Energía que tomó<br/>de {dist}", ROJO),
                   tercera]),
         Paragraph(f"Lo que le cobró {dist}", ST["h"]),
         Paragraph(texto_fac, ST["p"])]
    if mn:
        filas = [["Cargo fijo mensual", f"RD${f['cargo_fijo']:,.2f}"],
                 [txt_energia, f"RD${f['energia']:,.2f}"]]
        if f.get("uso_red"):
            filas.append([f"Cargo por uso de la red (por la energía que sus paneles envían a {dist})",
                          f"RD${f['uso_red']:,.2f}"])
        for nombre, monto in f.get("otros", []):
            filas.append([nombre, f"RD${monto:,.2f}"])
        filas.append(["Total a pagar", f"RD${f['total']:,.2f}"])
        s.append(tabla(filas))
    else:
        t = tarifa(c["tarifa"])
        e_deb = t.factura(neto) - t.fijo
        u_deb = s_["iny"] * c.get("precio_uso_red", 4.20)
        deb = t.fijo + e_deb + u_deb
        cob = f["total"]
        s += [comparacion([["", f"Lo que cobró {dist}", "Lo que debió cobrar"],
                           ["Cargo fijo mensual", f"RD${f['cargo_fijo']:,.2f}", f"RD${t.fijo:,.2f}"],
                           ["Energía", f"{f['kwh']:,} kWh · RD${f['energia']:,.2f}", f"{n1(neto)} kWh · RD${e_deb:,.2f}"],
                           [f"Uso de la red ({n1(s_['iny'])} kWh × RD${c.get('precio_uso_red', 4.20):.2f})",
                            f"RD${f.get('uso_red') or 0:,.2f}", f"RD${u_deb:,.2f}"],
                           ["<b>Total a pagar</b>", f"RD${cob:,.2f}", f"RD${deb:,.2f}"]]),
              Spacer(1, 2),
              Paragraph(f"<font color='#d23c3c'><b>{dist} le cobró unos RD${cob - deb:,.2f} de más</b></font> "
                        f"porque no le descontó la energía que sus paneles enviaron.", ST["p"])
              if cob > deb else Paragraph("", ST["p"])]
    s += [
          Paragraph("¿Cuánto se está ahorrando?", ST["h"]),
          barras(sin, f["total"]),
          Paragraph(f"Este mes usted se ahorró unos <b>RD${sin - f['total']:,.0f}</b> en su factura de luz.", ST["p"]),
          Paragraph("Antes y después de los paneles", ST["h"]),
          historico(hist)]
    if notas:
        s += [Paragraph("Algo para tomar en cuenta", ST["h"])] + [Paragraph(t, ST["p"]) for t in notas]
    s += [Spacer(1, 4),
          conclusion(c.get("conclusion") or "<b>Su sistema solar está funcionando bien.</b> Los paneles están "
                     f"produciendo lo esperado y su factura de {dist} bajó de forma importante.")]

    ruta = os.path.join(carpeta, c["archivo"])
    doc = SimpleDocTemplate(ruta, pagesize=letter, leftMargin=0.75 * inch, rightMargin=0.75 * inch,
                            topMargin=1.27 * inch, bottomMargin=0.68 * inch,
                            title=f"Resumen de su sistema solar - {c['lugar']} {c['cliente']}", author="Éfika Ingeniería")
    if c.get("anexo"):
        s += [PageBreak()] + anexo(c["anexo"])
    doc.build(s, onFirstPage=marco(c["mes"]), onLaterPages=marco(c["mes"]))
    print(ruta)
    print(f"Sin paneles: RD${sin:,.2f} · Factura: RD${f['total']:,.2f} · Ahorro: RD${sin - f['total']:,.2f}")


# ------------------------------------------------------------------ datos de Deye por periodo
def datos(planta, desde, hasta):
    d = ic.Deye(ic.leer_credenciales())
    ps = [p for p in d.plantas() if planta.lower() in p["nombre"].lower()]
    if len(ps) != 1:
        sys.exit("Plantas encontradas: " + "; ".join(p["nombre"] for p in ps) if ps else "Ninguna planta coincide")
    a, b = dt.date.fromisoformat(desde), dt.date.fromisoformat(hasta)
    items = []
    while a <= b:
        f2 = min(a + dt.timedelta(days=29), b)
        items += d.post("/station/history", {"stationId": ps[0]["id"], "granularity": 2,
                                             "startAt": a.isoformat(), "endAt": f2.isoformat()}).get("stationDataItems") or []
        a = f2 + dt.timedelta(days=1)
    t = {k: round(sum(i.get(f) or 0 for i in items), 1) for k, f in
         (("gen", "generationValue"), ("cons", "consumptionValue"), ("red", "purchaseValue"), ("iny", "gridValue"))}
    print(ps[0]["nombre"], f"{desde} a {hasta} ({len(items)} días, ambos extremos incluidos)")
    print(json.dumps(t))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("pdf"); p1.add_argument("carpeta")
    p2 = sub.add_parser("datos"); p2.add_argument("--planta", required=True)
    p2.add_argument("--desde", required=True); p2.add_argument("--hasta", required=True)
    a = ap.parse_args()
    generar(a.carpeta) if a.cmd == "pdf" else datos(a.planta, a.desde, a.hasta)
