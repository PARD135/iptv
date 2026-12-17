import re
from collections import Counter

def leer_reglas(ruta):
    cat, pais, canal, orden, defecto = {}, {}, [], [], None
    try:
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                origen, nuevo = [x.strip() for x in linea.split("=", 1)]
                nuevo = nuevo.replace("–", "-").replace("—", "-")
                if not nuevo:
                    nuevo = "-"
                o = origen.lower()
                if o.startswith("pais:"):
                    pais[o[5:].strip()] = nuevo
                elif o.startswith("canal:"):
                    canal.append((o[6:].strip(), nuevo))
                elif origen == "*":
                    defecto = nuevo
                else:
                    cat[o] = nuevo
                if nuevo and nuevo != "-" and nuevo not in orden:
                    orden.append(nuevo)
    except FileNotFoundError:
        pass
    return cat, pais, canal, orden, defecto

cat, pais, canal, orden, defecto = leer_reglas("grupos.txt")

with open("lista.m3u", encoding="utf-8", errors="ignore") as f:
    lineas = [l.rstrip("\r\n") for l in f]

def limpiar_comas(linea):
    salida, dentro = [], False
    for ch in linea:
        if ch == '"':
            dentro = not dentro
        if ch == "," and dentro:
            continue
        salida.append(ch)
    return "".join(salida)
    

bloques, actual = [], []
for l in lineas:
    if l.startswith("#EXTM3U") or not l.strip():
        continue
    actual.append(l)
    if not l.startswith("#"):
        bloques.append(actual)
        actual = []

originales, paises = Counter(), Counter()
vistos, resultado = set(), []

for b in bloques:
    idx = next((i for i, l in enumerate(b) if l.startswith("#EXTINF")), None)
    if idx is None:
        continue
    url = b[-1].strip()
    if url in vistos:
        continue  # canal repetido
    vistos.add(url)

    extinf = limpiar_comas(b[idx])
    
    m = re.search(r'group-title="([^"]*)"', extinf)
    partes = [p.strip() for p in (m.group(1) if m else "").split(";") if p.strip()] or ["Sin grupo"]
    originales[partes[0]] += 1

    mid = re.search(r'tvg-id="([^"]*)"', extinf)
    codigo = None
    if mid:
        c = re.search(r'\.([a-z]{2})(?:@|$)', mid.group(1).lower())
        codigo = c.group(1) if c else None
    if codigo:
        paises[codigo] += 1

    nombre = extinf.rsplit(",", 1)[-1].lower()
    grupo = None

    # 1) reglas por nombre de canal
    for texto, nuevo in canal:
        if texto in nombre:
            grupo = nuevo
            break
    # 2) reglas por pais
    if grupo is None and codigo in pais:
        grupo = pais[codigo]
    # 3) reglas por categoria
    if grupo is None:
        for p in partes:
            if p.lower() in cat:
                grupo = cat[p.lower()]
            elif defecto is not None:
                grupo = defecto
            else:
                grupo = p
            if grupo and grupo != "-":
                break

    if not grupo or grupo == "-":
        continue  # eliminado

 #   if m:
 #       b[idx] = re.sub(r'group-title="[^"]*"', lambda _: 'group-title="%s"' % grupo, extinf, count=1)
  #  else:
  #      b[idx] = re.sub(r'^(#EXTINF:-?\d+(?:\.\d+)?)', lambda x: x.group(1) + ' group-title="%s"' % grupo, extinf, count=1)
  #  resultado.append((grupo, b))

    nombre_real = extinf.rsplit(",", 1)[-1].strip()
    logo = re.search(r'tvg-logo="([^"]*)"', extinf)
    tid = re.search(r'tvg-id="([^"]*)"', extinf)
    attrs = ""
    if tid:
        attrs += ' tvg-id="%s"' % tid.group(1)
    if logo:
        attrs += ' tvg-logo="%s"' % logo.group(1)
    b = ['#EXTINF:-1%s group-title="%s",%s' % (attrs, grupo, nombre_real), b[-1].strip()]
    resultado.append((grupo, b))

resultado.sort(key=lambda x: (orden.index(x[0]) if x[0] in orden else len(orden), x[0].lower()))

with open("lista.m3u", "w", encoding="utf-8") as f:
    f.write("#EXTM3U\n")
    for _, b in resultado:
        f.write("\n".join(b) + "\n")

print("=== Categorias originales ===")
for g, n in originales.most_common():
    print(f"{g} = {n}")
print("=== Paises encontrados (codigo = canales) ===")
for g, n in paises.most_common():
    print(f"{g} = {n}")
print("=== Carpetas finales ===")
for g, n in Counter(x[0] for x in resultado).most_common():
    print(f"{g} = {n}")
print(f"Total en lista final: {len(resultado)} canales")

print("=== Revision final ===")
sin_grupo = 0
with open("lista.m3u", encoding="utf-8") as f:
    for l in f:
        if not l.startswith("#EXTINF"):
            continue
        if not re.search(r'group-title="[^"]+"', l):
            sin_grupo += 1
            if sin_grupo <= 5:
                print("SIN GRUPO:", l.strip()[:250])
        if "\\" in l:
            print("CON BARRA:", l.strip()[:250])
print("Canales sin group-title:", sin_grupo)
