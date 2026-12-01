"""Prepara la lectura completa (3.851 publicaciones) en bloques de 50 con el mismo prompt de la sección 5."""
import json, re
from pathlib import Path
import openpyxl

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent
TAM = 100

# Encabezado idéntico al exportado por exportar_lote() (instrucciones + códigos + ejemplos)
lote_ref = (BASE / 'ia_lotes' / 'Daniela_L002.txt').read_text(encoding='utf-8')
encabezado = lote_ref[:lote_ref.index('Publicaciones (')]
# Ajuste tras el piloto (44/100 fichas anotaban alternativa): solo dudas reales
ANT = '- Si dudas entre dos códigos de problema, elige el más cercano según las definiciones y escribe en observacion "alternativa: <otro código>".'
assert ANT in encabezado
encabezado = encabezado.replace(ANT, '- Si dos códigos de problema calzan igual de bien y las definiciones no permiten decidir, elige uno y escribe en observacion "alternativa: <otro código>". No la anotes si un código es claramente el más cercano (lo normal es que la mayoría de las fichas no la lleve).')

pubs = {}
for rev in ['Daniela', 'Joaquin']:
    ws = openpyxl.load_workbook(BASE / 'reparto' / f'planilla_lectura_{rev}.xlsx', read_only=True)['Lectura']
    filas = list(ws.iter_rows(values_only=True)); ix = {c: i for i, c in enumerate(filas[0])}
    for r in filas[1:]:
        pubs.setdefault(r[0], {k: r[ix[k]] for k in ('id_publicacion', 'nucleo', 'revision_literatura', 'anio', 'titulo', 'palabras_clave', 'resumen', 'muestra_comun')})
assert len(pubs) == 3851, len(pubs)
orden = sorted(pubs.values(), key=lambda p: (p['nucleo'] != 'IN', p['id_publicacion']))
(AQUI / 'corpus_lectura.json').write_text(json.dumps(orden, ensure_ascii=False), encoding='utf-8')

dir_b = AQUI / 'bloques'; dir_b.mkdir(exist_ok=True)
(AQUI / 'respuestas').mkdir(exist_ok=True)
for b in range(0, len(orden), TAM):
    grupo = orden[b:b + TAM]
    texto = encabezado + f'Publicaciones ({len(grupo)}):\n'
    for r in grupo:
        texto += (f"\n### {r['id_publicacion']}\nT: {r['titulo']}\nK: {(r['palabras_clave'] or '')[:250]}\n"
                  f"R: {r['resumen'] or '(sin resumen)'}\n")
    (dir_b / f'B{b // TAM + 1:03d}.txt').write_text(texto, encoding='utf-8')
print('bloques:', -(-len(orden) // TAM), '| núcleo IN:', sum(p['nucleo'] == 'IN' for p in orden))
