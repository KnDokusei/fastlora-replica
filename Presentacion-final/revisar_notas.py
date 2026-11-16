#!/usr/bin/env python3
"""Revisa que cada nota de pdfpc quepa en su panel sin desplazarse.

    python3 revisar_notas.py [presentacion_final.pdf]

Lee las notas del PDF con mutool y simula como las dibuja pdfpc 4.6 en modo
Markdown: WebKit con la hoja /usr/share/pdfpc/css/notes.css (Verdana de 20 pt,
margen de 8 px y 1 em entre parrafos). El tamano del panel sale del codigo de
pdfpc (presenter.vala): ancho = (1 - current-size) del monitor del presentador;
alto = 90 % del alto menos la diapositiva siguiente, que mide el minimo entre
next-height del 90 % y el ancho del panel dividido por la razon de aspecto.
Es una estimacion: la ultima palabra exacta de cada linea puede variar.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

from PIL import ImageFont

FUENTE = "/usr/share/fonts/truetype/fauxdana-zorin-os/Fauxdana-Regular.ttf"  # metricas de Verdana
PANTALLA = (1920, 1080)
RAZON = 16 / 9
DISENOS = {  # nombre: (current-size, next-height, tamano de letra en pt)
    "pdfpc por defecto, 20 pt": (60, 70, 20),
    "pdfpcrc del proyecto, 20 pt": (50, 30, 20),
    "pdfpcrc del proyecto, 24 pt": (50, 30, 24),
}
LEER = """var doc = Document.openDocument(scriptArgs[0]);
for (var i = 0; i < doc.countPages(); i++) {
  var a = doc.loadPage(i).getAnnotations();
  for (var j = 0; j < a.length; j++) print("@@" + (i + 1) + "@@" + a[j].getContents());
}"""


def notas(pdf):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(LEER)
    salida = subprocess.run(["mutool", "run", f.name, pdf], capture_output=True, text=True,
                            check=True).stdout
    pathlib.Path(f.name).unlink()
    partes = re.split(r"@@(\d+)@@", salida)[1:]
    return [(int(partes[i]), partes[i + 1].strip()) for i in range(0, len(partes), 2)]


def panel(current, siguiente):
    w, h = PANTALLA
    ancho = w * (1 - current / 100)
    alto = 0.9 * h - min(siguiente / 100 * 0.9 * h, ancho / RAZON)
    return ancho, alto


def alto_texto(texto, ancho, pt):
    px = pt * 96 / 72
    fuente = ImageFont.truetype(FUENTE, round(px))
    util = ancho - 16 - 0.03 * ancho  # margenes del body y barra de desplazamiento
    lineas = 0
    parrafos = [p for p in texto.split("\n\n") if p.strip()]
    for p in parrafos:
        linea = ""
        for palabra in p.split():
            prueba = (linea + " " + palabra).strip()
            if fuente.getlength(prueba) <= util or not linea:
                linea = prueba
            else:
                lineas += 1
                linea = palabra
        lineas += 1
    return 16 + px * (len(parrafos) + 1) + lineas * px * 1.215, lineas


def main():
    pdf = sys.argv[1] if len(sys.argv) > 1 else "presentacion_final.pdf"
    todas = notas(pdf)
    peor = {}
    print(f"{len(todas)} notas en {pdf}")
    for nombre, (cs, nh, pt) in DISENOS.items():
        ancho, alto = panel(cs, nh)
        fuera = []
        for pag, texto in todas:
            h, lineas = alto_texto(texto, ancho, pt)
            peor[nombre] = max(peor.get(nombre, 0), h / alto)
            if h > alto:
                fuera.append(f"p{pag} ({lineas} líneas, {h:.0f} de {alto:.0f} px)")
        estado = "todas caben" if not fuera else "no caben: " + ", ".join(fuera)
        print(f"- {nombre} (panel de {ancho:.0f} x {alto:.0f} px): {estado}; "
              f"la más larga usa el {100 * peor[nombre]:.0f} %")
    palabras = [len(t.split()) for _, t in todas]
    print(f"Palabras por nota: máximo {max(palabras)}, total {sum(palabras)}")


if __name__ == "__main__":
    main()
