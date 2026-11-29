"""Genera la imagen PNG del tablero de Coordenadas (HTML renderizado con html2image)."""
import html as _html
import os
import tempfile
from io import BytesIO

_CHROME_CANDIDATOS = [
    "/usr/bin/google-chrome-stable",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]
_CHROME_FLAGS = ["--no-sandbox", "--disable-setuid-sandbox", "--disable-gpu",
                 "--hide-scrollbars", "--force-color-profile=srgb"]

PAD = 24
TITULO_H = 70
CABECERA = 170    # ancho de la columna de filas y alto de la fila de columnas
CELDA = 160
GAP = 8


def _esc(texto):
    return _html.escape(str(texto), quote=True)


def _chrome_path():
    for p in _CHROME_CANDIDATOS:
        if os.path.exists(p):
            return p
    return None


_FUENTES = [
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _ancho_texto(texto, tam):
    """Ancho en px del texto en negrita (mide con la fuente real si está, si no estima)."""
    try:
        from PIL import ImageFont
        for ruta in _FUENTES:
            if os.path.exists(ruta):
                return ImageFont.truetype(ruta, tam).getlength(texto)
    except Exception:
        pass
    return len(texto) * tam * 0.75


def _tam_fuente(texto, base, minimo, ancho=118):
    """El tamaño más grande (<= base) en el que la palabra más larga entra en `ancho` px sin cortarse."""
    palabras = str(texto).split() or [" "]
    larga = max(palabras, key=lambda p: _ancho_texto(p, base))
    for tam in range(base, minimo - 1, -1):
        if _ancho_texto(larga, tam) <= ancho:
            return tam
    return minimo


def construir_html(game):
    st = game.board.state
    n = st.tamanio
    ancho = PAD * 2 + CABECERA + n * (CELDA + GAP)
    visibles = game.board.visibles()
    aciertos = len(game.board.aciertos())
    fallos_dict = game.board.fallos()
    fallos = len(fallos_dict)

    # Durante la partida las cartas falladas no se muestran en la grilla (no se revela cuál era),
    # pero sus pistas se listan abajo porque no se pueden repetir.
    pie = ""
    alto_pie = 0
    if fallos_dict and st.fase_actual != "Finalizado":
        chips = "".join('<span class="chip">{}</span>'.format(_esc(r["pista"])) for r in fallos_dict.values())
        pie = '<div class="pie"><div class="pie-tit">PISTAS FALLADAS (no se pueden repetir)</div>{}</div>'.format(chips)
        por_fila = max(1, (ancho - PAD * 2) // 190)
        alto_pie = 70 + 48 * ((fallos + por_fila - 1) // por_fila)
    alto = PAD * 2 + TITULO_H + CABECERA + n * (CELDA + GAP) + alto_pie

    celdas = ['<div class="esquina"></div>']
    for letra, palabra in st.columnas.items():
        celdas.append(
            '<div class="cab col"><div class="id">{}</div>'
            '<div class="pal" style="font-size:{}px">{}</div></div>'.format(
                letra, _tam_fuente(palabra, 26, 11), _esc(palabra)))

    for numero, palabra in st.filas.items():
        celdas.append(
            '<div class="cab fila"><div class="id">{}</div>'
            '<div class="pal" style="font-size:{}px">{}</div></div>'.format(
                numero, _tam_fuente(palabra, 26, 11), _esc(palabra)))
        for letra in st.columnas:
            coord = letra + numero
            r = visibles.get(coord)
            if r is None:
                celdas.append('<div class="celda pendiente"><div class="grande">{}</div></div>'.format(coord))
            else:
                clase = "acierto" if r["resultado"] == "acierto" else "fallo"
                marca = "&#10003;" if clase == "acierto" else "&#10007;"
                celdas.append(
                    '<div class="celda {clase}"><div class="coord">{coord}</div><div class="marca">{marca}</div>'
                    '<div class="pista" style="font-size:{fs}px">{pista}</div>'
                    '<div class="quien">{quien}</div></div>'.format(
                        clase=clase, coord=coord, marca=marca, pista=_esc(r["pista"]),
                        fs=_tam_fuente(r["pista"], 30, 11), quien=_esc(r["jugador"])))

    html = """<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ width: {ancho}px; height: {alto}px; background: #1f3b57;
       font-family: "Liberation Sans", "DejaVu Sans", Arial, sans-serif; padding: {pad}px; }}
.titulo {{ height: {titulo_h}px; display: flex; align-items: center; justify-content: space-between;
          color: #fff; padding: 0 6px 14px; }}
.titulo h1 {{ font-size: 34px; letter-spacing: 1px; }}
.titulo .dicc {{ font-size: 20px; color: #f6a6b2; letter-spacing: 0; }}
.titulo .marcador {{ font-size: 22px; font-weight: bold; }}
.titulo .ok {{ color: #7ee2a0; }} .titulo .ko {{ color: #ff9b9b; }}
.grilla {{ display: grid; gap: {gap}px;
          grid-template-columns: {cab}px repeat({n}, {celda}px);
          grid-template-rows: {cab}px repeat({n}, {celda}px); }}
.cab {{ background: #f6a6b2; border-radius: 14px; border: 4px solid #e57f90;
       display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 8px; }}
.cab .id {{ width: 50px; height: 50px; border-radius: 50%; background: #1f3b57; color: #fff;
           font-size: 30px; font-weight: bold; display: flex; align-items: center; justify-content: center;
           margin-bottom: 10px; }}
.cab .pal {{ background: #fff; color: #111; font-weight: bold; text-align: center; padding: 6px 8px;
            border-radius: 6px; line-height: 1.1; max-width: 100%; word-break: break-word; }}
.celda {{ border-radius: 12px; position: relative; display: flex; flex-direction: column;
         align-items: center; justify-content: center; padding: 10px; text-align: center; }}
.pendiente {{ background: #8ecae6; border: 4px dashed #5fa8cc; }}
.pendiente .grande {{ font-size: 46px; font-weight: bold; color: #4d8fb0; }}
.acierto {{ background: #2e9d5b; border: 4px solid #1f7a43; color: #fff; }}
.fallo {{ background: #b9474f; border: 4px solid #8f2f36; color: #fff; }}
.coord {{ position: absolute; top: 6px; left: 10px; font-size: 18px; font-weight: bold; opacity: .85; }}
.marca {{ position: absolute; top: 2px; right: 10px; font-size: 26px; font-weight: bold; }}
.pista {{ font-weight: bold; line-height: 1.1; word-break: break-word; }}
.fallo .pista {{ text-decoration: line-through; }}
.pie {{ margin-top: 18px; background: #16304a; border-radius: 12px; padding: 12px 14px; }}
.pie-tit {{ color: #ff9b9b; font-size: 18px; font-weight: bold; margin-bottom: 8px; }}
.chip {{ display: inline-block; background: #b9474f; color: #fff; font-size: 20px; font-weight: bold;
        padding: 6px 14px; border-radius: 18px; margin: 0 8px 8px 0; }}
.quien {{ position: absolute; bottom: 6px; left: 0; right: 0; font-size: 14px; opacity: .85;
         white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding: 0 6px; }}
</style></head><body>
<div class="titulo"><h1>COORDENADAS {n}x{n} <span class="dicc">{dicc}</span></h1>
<div class="marcador"><span class="ok">&#10003; {aciertos}</span> &nbsp; <span class="ko">&#10007; {fallos}</span>
&nbsp; Mazo: {mazo}</div></div>
<div class="grilla">{celdas}</div>
{pie}
</body></html>""".format(
        ancho=ancho, alto=alto, pad=PAD, titulo_h=TITULO_H, gap=GAP, cab=CABECERA, celda=CELDA, n=n,
        aciertos=aciertos, fallos=fallos, mazo=len(game.board.cartas), celdas="\n".join(celdas), pie=pie, dicc=_esc(game.board.nombre_diccionario().upper()))
    return html, ancho, alto


def render_tablero(game):
    """PNG del tablero en un BytesIO. Lanza excepción si no se puede renderizar."""
    from html2image import Html2Image
    html, w, h = construir_html(game)
    with tempfile.TemporaryDirectory() as tmpdir:
        kwargs = dict(output_path=tmpdir, size=(w, h), custom_flags=_CHROME_FLAGS)
        chrome = _chrome_path()
        if chrome:
            kwargs["browser_executable"] = chrome
        hti = Html2Image(**kwargs)
        paths = hti.screenshot(html_str=html, save_as="coordenadas.png")
        with open(paths[0], "rb") as f:
            buf = BytesIO(f.read())
    buf.seek(0)
    return buf
