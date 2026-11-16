"""Datos para los gráficos de la presentación final que no están en el informe.

Uso (desde la raíz del repositorio):  .venv/bin/python Presentacion-final/generar_datos.py
Lee results/semillas/analisis_variantes*.csv (scripts/analizar_semillas.py) y escribe Presentacion-final/datos/*.dat.
Los demás gráficos leen Informe-final/datos/mae_r.dat y Figuras/datos/fig6.dat.
"""
from pathlib import Path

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

# MAE de la EE (bits/mJ) con 1 y con 5 corridas de FLoRa
VARIANTES_EE = ["base", "toa_potencia_flora", "como_flora"]
v = pd.read_csv(SEM / "analisis_variantes.csv").set_index("VARIANTE").loc[VARIANTES_EE]
pd.DataFrame({"x": range(1, len(v) + 1), "r1": v.MAE_EE_R1.values, "r5": v.MAE_EE_R5.values},
             index=v.index).to_csv(SALIDA / "ee.dat", sep=" ", float_format="%.4f", index_label="variante")

print((SALIDA / "sesgo500.dat").read_text())
print((SALIDA / "ee.dat").read_text())

# Fig. 3c de [1] hecha con la réplica: un nodo a 50 m, PDR contra SF para cada potencia
e1 = pd.read_csv(RAIZ / "results/exp1/model_verification_simple.csv", index_col=0)
e1 = e1[e1.DIST == 50]
fig3c = pd.concat({f"{h}{tp}": e1[e1.TP == tp].set_index("SF")[f"{h}_pdr"]
                   for tp in sorted(e1.TP.unique()) for h in ("flora", "model")}, axis=1)
fig3c.to_csv(SALIDA / "fig3c.dat", sep=" ", float_format="%.4f")

# Tabla 6 de [1] con 1 corrida de FLoRa (la de los autores) y con 5, y el piso de ruido con 5 (×10⁻²)
r = pd.read_csv(SEM / "analisis_por_semillas.csv")
celdas = {k: (r[r.R == R].pivot(index="NUM_END_DEVICES", columns="NUM_GATEWAYS", values=c) * 100)
          for k, R, c in [(1, 1, "MAE_PDR"), (5, 5, "MAE_PDR"), ("piso", 5, "PISO_PDR")]}
coma = lambda x: f"{x:.3f}".replace(".", ",")
with open(SALIDA / "tabla6.tex", "w") as f:
    f.write("% Generado por generar_datos.py: nodos & MAE con 1 corrida (GW 1-4) & MAE con 5 corridas (GW 1-4)\n")
    for n in celdas[1].index:
        # \destacar marca la celda que destacó el avance (500 nodos, 4 GW) y la fila de 500 nodos con 5 corridas
        uno = " & ".join(f"\\destacar{{{coma(v)}}}" if (n, g) == (500, 4) else coma(v)
                         for g, v in celdas[1].loc[n].items())
        cinco = " & ".join(f"\\destacar{{{coma(v)}}}" if n == 500 else coma(v) for v in celdas[5].loc[n])
        f.write(f"{n} & {uno} & {cinco} \\\\\n")
print((SALIDA / "tabla6.tex").read_text())
print("Piso con 5 corridas:\n", celdas["piso"].round(3))
