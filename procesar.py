import re
from collections import Counter

def leer_reglas(ruta):
    reglas, orden, defecto = {}, [], None
    try:
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                origen, nuevo = [x.strip() for x in linea.split("=", 1)]
                if origen == "*":
                    defecto = nuevo
                else:
                    reglas[origen.lower()] = nuevo
                if nuevo and nuevo != "-" and nuevo not in orden:
                    orden.append(nuevo)
    except FileNotFoundError:
        pass
    return reglas, orden, defecto

reglas, orden, defecto = leer_reglas("grupos.txt")

with open("lista.m3u", encoding="utf-8", errors="ignore") as f:
    lineas = [l.rstrip("\r\n") for l in f]

bloques, actual = [], []
for l in lineas:
    if l.startswith("#EXTM3U") or not l.strip():
        continue
    actual.append(l)
    if not l.startswith("#"):
        bloques.append(actual)
        actual = []

originales = Counter()
resultado = []

for b in bloques:
    idx = next((i for i, l in enumerate(b) if l.startswith("#EXTINF")), None)
    if idx is None:
        continue
    m = re.search(r'group-title="([^"]*)"', b[idx])
    partes = [p.strip() for p in (m.group(1) if m else "").split(";") if p.strip()] or ["Sin grupo"]
    originales[partes[0]] += 1

    grupo = None
    for p in partes:
        if p.lower() in reglas:
            nuevo = reglas[p.lower()]
        elif defecto is not None:
            nuevo = defecto
        else:
            nuevo = p
        if nuevo and nuevo != "-":
            grupo = nuevo
            break
    if grupo is None:
        continue  # grupo eliminado

    if m:
        b[idx] = re.sub(r'group-title="[^"]*"', lambda _: 'group-title="%s"' % grupo, b[idx], count=1)
    else:
        b[idx] = re.sub(r'^(#EXTINF:-?\d+(?:\.\d+)?)', lambda x: x.group(1) + ' group-title="%s"' % grupo, b[idx], count=1)
    resultado.append((grupo, b))

resultado.sort(key=lambda x: (orden.index(x[0]) if x[0] in orden else len(orden), x[0].lower()))

with open("lista.m3u", "w", encoding="utf-8") as f:
    f.write("#EXTM3U\n")
    for _, b in resultado:
        f.write("\n".join(b) + "\n")

print("=== Grupos originales encontrados ===")
for g, n in originales.most_common():
    print(f"{g} = {n} canales")
print(f"Total en lista final: {len(resultado)} canales")
