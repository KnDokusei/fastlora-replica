"""Datos para los gráficos de la presentación final que no están en el informe.

Uso (desde la raíz del repositorio):  .venv/bin/python Presentacion-final/generar_datos.py
Lee results/semillas/analisis_variantes*.csv (scripts/analizar_semillas.py) y results/demo/ (scripts/demo.py), y
escribe Presentacion-final/datos/.
Los demás gráficos leen Informe-final/datos/mae_r.dat y Figuras/datos/fig6.dat.
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "Presentacion-final" / "datos"
SALIDA.mkdir(exist_ok=True)
SEM = RAIZ / "results/semillas"

# Sesgo de la PDR (FLoRa - modelo, ×10⁻²) y % de nodos con |z| > 2 en 500 nodos, contra el promedio de 5 corridas.
# El orden de las filas es el de las etiquetas del gráfico (de abajo hacia arriba).
VARIANTES_500 = ["como_flora", "toa_potencia_flora", "como_flora_sin_toa_potencia", "mismo_sf_1dB", "base"]
t = pd.read_csv(SEM / "analisis_variantes_por_tamano.csv")
t = t[t.NUM_END_DEVICES == 500].set_index("VARIANTE").loc[VARIANTES_500]
pd.DataFrame({"y": range(1, len(t) + 1), "sesgo": t.SESGO_PDR.values * 100, "z": t.Z_MAYOR_2.values * 100},
             index=t.index).to_csv(SALIDA / "sesgo500.dat", sep=" ", float_format="%.4f", index_label="variante")

# MAE de la EE (bits/mJ), cambiando una cosa por vez: el del artículo (1 corrida), con el ToA y la potencia
# de FLoRa, y además contra el promedio de 5 corridas. pct: como % de la EE media de FLoRa en las 80 redes.
v = pd.read_csv(SEM / "analisis_variantes.csv").set_index("VARIANTE")
ee_media = pd.read_csv(RAIZ / "results/exp2/model_verification_full.csv", index_col=0).flora_EE.mean()
mae_ee = pd.Series({"articulo": v.MAE_EE_R1["base"], "toa_potencia": v.MAE_EE_R1["toa_potencia_flora"],
                    "toa_potencia_r5": v.MAE_EE_R5["toa_potencia_flora"]})
pd.DataFrame({"x": range(1, 4), "mae": mae_ee.values, "pct": mae_ee.values / ee_media * 100},
             index=mae_ee.index).to_csv(SALIDA / "ee.dat", sep=" ", float_format="%.4f", index_label="paso")
print(f"EE media de FLoRa: {ee_media:.4f} bits/mJ")

print((SALIDA / "sesgo500.dat").read_text())
print((SALIDA / "ee.dat").read_text())

# Fig. 3c de [1] hecha con la réplica: un nodo a 50 m, PDR contra SF para cada potencia
e1 = pd.read_csv(RAIZ / "results/exp1/model_verification_simple.csv", index_col=0)
e1 = e1[e1.DIST == 50]
fig3c = pd.concat({f"{h}{tp}": e1[e1.TP == tp].set_index("SF")[f"{h}_pdr"]
                   for tp in sorted(e1.TP.unique()) for h in ("flora", "model")}, axis=1)
fig3c.to_csv(SALIDA / "fig3c.dat", sep=" ", float_format="%.4f")

# Tabla 6 de [1] con 1 corrida de FLoRa (la de los autores) y con 5, y el piso de ruido con 5.
# MAE de la PDR en puntos porcentuales (×10⁻² de la fracción). Cada celda lleva un fondo rojo más intenso
# cuanto mayor es el error, para leerla como mapa de color (\cellcolor, beamer con xcolor=table).
r = pd.read_csv(SEM / "analisis_por_semillas.csv")
celdas = {k: (r[r.R == R].pivot(index="NUM_END_DEVICES", columns="NUM_GATEWAYS", values=c) * 100)
          for k, R, c in [(1, 1, "MAE_PDR"), (5, 5, "MAE_PDR"), ("piso", 5, "PISO_PDR")]}
coma = lambda x: f"{x:.2f}".replace(".", ",")
celda = lambda v: f"\\cellcolor{{usmRojo!{round(min(60, max(0, 65 * (v - 0.28) / 0.79)))}}}{coma(v)}"
with open(SALIDA / "tabla6.tex", "w") as f:
    f.write("% Generado por generar_datos.py: nodos & MAE con 1 corrida (GW 1-4) & MAE con 5 corridas (GW 1-4)\n")
    for n in celdas[1].index:
        uno = " & ".join(celda(v) for v in celdas[1].loc[n])
        cinco = " & ".join(celda(v) for v in celdas[5].loc[n])
        f.write(f"{n} & {uno} & {cinco} \\\\\n")
print((SALIDA / "tabla6.tex").read_text())
print("Piso con 5 corridas:\n", celdas["piso"].round(3))

# Una de las 80 redes (500 nodos, 4 gateways) para el mapa de lo que se simuló: posición y SF de cada nodo
f2 = pd.read_csv(RAIZ / "results/exp2/model_verification_full.csv", index_col=0)
red = f2[(f2.NUM_END_DEVICES == 500) & (f2.NUM_GATEWAYS == 4)]
red = red[red.RUN_NO == red.RUN_NO.min()]
red[red.END_DEVICE.notna()].assign(SF=lambda d: d.SF.astype(int))[["POS_X", "POS_Y", "SF"]].to_csv(
    SALIDA / "red500.dat", sep=" ", index=False)
red[red.GATEWAY.notna()][["POS_X", "POS_Y"]].to_csv(SALIDA / "gw500.dat", sep=" ", index=False)

# Efecto de cada diferencia en el error medio de la PDR de las 80 redes (1 corrida, puntos porcentuales).
# Cada fila va de la base al valor con la corrección: ep/em son los tramos hacia la derecha o la izquierda
# de la base (barras de error de pgfplots) y "sube" separa las que empeoran. Orden de abajo hacia arriba,
# el mismo de las etiquetas del gráfico.
VARIANTES_PDR = ["como_flora", "toa_potencia_flora", "preambulo_6", "ec11_raiz2", "omega_fila_victima", "mismo_sf_1dB"]
v2 = pd.read_csv(RAIZ / "results/variantes/exp2_resumen.csv").set_index("VARIANTE").MAE_PDR * 100
base = v2["base"]
filas = pd.DataFrame({"y": range(1, len(VARIANTES_PDR) + 1), "mae": v2[VARIANTES_PDR].values}, index=VARIANTES_PDR)
filas["ep"] = (base - filas.mae).clip(lower=0)
filas["em"] = (filas.mae - base).clip(lower=0)
filas["sube"] = (filas.mae > base).astype(int)
filas["cambio"] = (filas.mae / base - 1) * 100
filas.to_csv(SALIDA / "variantes.dat", sep=" ", float_format="%.4f", index_label="variante")
print(f"base {base:.4f}\n", (SALIDA / "variantes.dat").read_text())

# Demostración en vivo (scripts/demo.py): la red 0 de 10 nodos y 3 gateways, con la PDR de cada nodo en dos
# simulaciones de FLoRa (semillas 0 y 1) y en el modelo, en %. Se resalta el nodo en que más cambia FLoRa.
DEMO = RAIZ / "results/demo/n10_gw3_r0"
d = pd.read_csv(DEMO / "demo.csv")
t = pd.read_csv(DEMO / "demo_tiempos.csv").iloc[0]
un = lambda x: f"{x:.1f}".replace(".", ",")
mas = (d.flora_s0 - d.flora_s1).abs().idxmax()
with open(SALIDA / "demo.tex", "w") as f:
    f.write("% Generado por generar_datos.py: nodo & SF & FLoRa, semilla 0 & semilla 1 & FAST-LoRa (PDR en %)\n")
    for i, r in d.iterrows():
        f.write(("\\rowcolor{usmDorado!30}" if i == mas else "")
                + f"{int(r.nodo)} & {int(r.SF)} & {un(r.flora_s0)} & {un(r.flora_s1)} & {un(r.modelo)} \\\\\n")
dif = lambda x, y: un((d[x] - d[y]).abs().mean())
with open(SALIDA / "demo_cifras.tex", "w") as f:
    f.write("% Generado por generar_datos.py: tiempos y diferencias medias (puntos de PDR) de la demostración\n"
            f"\\def\\demoTflora{{{un((t.T_FLORA_S0_S + t.T_FLORA_S1_S) / 2)}}}\n"
            f"\\def\\demoTmodelo{{{f'{t.T_MODELO_MS:.2f}'.replace('.', ',')}}}\n"
            f"\\def\\demoFloraFlora{{{dif('flora_s0', 'flora_s1')}}}\n"
            f"\\def\\demoModeloUno{{{dif('modelo', 'flora_s0')}}}\n"
            f"\\def\\demoModeloDos{{{dif('modelo', 'flora_s1')}}}\n"
            f"\\def\\demoNodo{{{int(d.nodo[mas])}}}\n")
red = f2[(f2.NUM_END_DEVICES == 10) & (f2.NUM_GATEWAYS == 3) & (f2.RUN_NO == 0)]
nodos10 = red[red.END_DEVICE.notna()].assign(nodo=lambda x: x.END_DEVICE.astype(int) + 1)
# El número va a la izquierda del nodo si hay otro a menos de 50 m a su derecha, para que no se monten
xy = nodos10[["POS_X", "POS_Y"]].to_numpy()
nodos10["izq"] = [int(any(0 < xy[j, 0] - xy[i, 0] and np.hypot(*(xy[j] - xy[i])) < 50 for j in range(len(xy))))
                  for i in range(len(xy))]
nodos10[["POS_X", "POS_Y", "nodo", "izq"]].to_csv(SALIDA / "red10.dat", sep=" ", index=False)
red[red.GATEWAY.notna()][["POS_X", "POS_Y"]].to_csv(SALIDA / "gw10.dat", sep=" ", index=False)
print((SALIDA / "demo.tex").read_text(), (SALIDA / "demo_cifras.tex").read_text())
