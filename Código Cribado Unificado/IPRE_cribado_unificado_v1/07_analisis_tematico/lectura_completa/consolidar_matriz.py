"""Valida las respuestas por bloque y arma consolidado/matriz_lectura_IA.xlsx (una fila por publicación)."""
import json, re, sys
from collections import Counter
from pathlib import Path
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent
PROCESOS = ['perforacion', 'tronadura', 'carguio_excavacion', 'acarreo', 'transporte_continuo', 'riego_control_polvo', 'caminos',
            'abastecimiento', 'desague', 'mantenimiento_equipos', 'mina_general', 'otro']
PROBLEMAS = ['diseno', 'planificacion', 'asignacion_despacho', 'ejecucion_operacion', 'mantenimiento_confiabilidad',
             'reemplazo_ciclo_vida', 'ambiente_seguridad', 'automatizacion_control', 'otro']
CAMPOS = ['proceso', 'procesos_secundarios', 'problema', 'objetivo', 'metodologias', 'datos', 'indicadores', 'resultados', 'observacion']

corpus = json.loads((AQUI / 'corpus_lectura.json').read_text(encoding='utf-8'))
pedidas = {}
for f in sorted((AQUI / 'bloques').glob('B*.txt')):
    for i in re.findall(r'^### (\S+)', f.read_text(encoding='utf-8'), re.M):
        pedidas[i] = f.stem

lect, avisos = {}, []
for f in sorted((AQUI / 'respuestas').glob('B*.json')):
    t = f.read_text(encoding='utf-8'); i, j = t.find('['), t.rfind(']')
    try:
        datos = json.loads(t[i:j + 1])
    except Exception as e:
        avisos.append(f'{f.name}: JSON ilegible ({e})'); continue
    bloque = f.stem.split('_')[0]
    for d in datos:
        pid = str(d.get('id_publicacion', '')).strip()
        if pedidas.get(pid) != bloque:
            avisos.append(f'{f.name}: id ajeno al bloque {pid}'); continue
        obs = str(d.get('observacion', '') or '').strip()
        for campo, validos in (('proceso', PROCESOS), ('problema', PROBLEMAS)):
            v = str(d.get(campo, '') or '').strip().lower()
            if v not in validos:
                obs = (f'[{campo} inválido: {v}] ' + obs).strip(); v = ''
                avisos.append(f'{pid}: {campo} inválido')
            d[campo] = v
        sec = [x.strip().lower() for x in str(d.get('procesos_secundarios', '') or '').split(';') if x.strip()]
        d['procesos_secundarios'] = '; '.join(x for x in sec if x in PROCESOS and x != d['proceso'])
        d['observacion'] = obs
        if d['proceso'] == 'otro' and not obs.startswith('otro:'):
            avisos.append(f'{pid}: proceso otro sin "otro: <nombre>"')
        lect[pid] = {k: str(d.get(k, '') or '').strip() for k in CAMPOS}

faltan = [p['id_publicacion'] for p in corpus if p['id_publicacion'] not in lect]
por_bloque = Counter(pedidas[x] for x in faltan)

wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Lectura'
cab = ['id_publicacion', 'bloque', 'nucleo', 'muestra_comun', 'revision_literatura', 'anio', 'titulo', 'palabras_clave', 'resumen'] + CAMPOS + ['fuente_lectura']
ws.append(cab)
for p in corpus:
    l = lect.get(p['id_publicacion'])
    ws.append([p['id_publicacion'], pedidas[p['id_publicacion']], p['nucleo'], p['muestra_comun'], p['revision_literatura'], p['anio'],
               p['titulo'], p['palabras_clave'], p['resumen']] + ([l[k] for k in CAMPOS] + ['IA sin revisar'] if l else [''] * len(CAMPOS) + ['']))
for c in ws[1]:
    c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F4E78')
for col, w in zip('ABCDEFGHIJKLMNOPQRS', [26, 7, 7, 8, 8, 6, 45, 25, 60, 18, 20, 20, 45, 50, 40, 35, 45, 30, 14]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = 'B2'; ws.auto_filter.ref = ws.dimensions

def hoja(nombre, conteo, titulo):
    h = wb.create_sheet(nombre); h.append([titulo, 'N']); [h.append(list(kv)) for kv in conteo.most_common()]
    h['A1'].font = h['B1'].font = Font(bold=True); h.column_dimensions['A'].width = 45
hoja('Conteo_proceso', Counter(l['proceso'] for l in lect.values()), 'proceso')
hoja('Conteo_problema', Counter(l['problema'] for l in lect.values()), 'problema')
hoja('Resumen_otro', Counter(m.group(1).strip().lower() for l in lect.values() for m in [re.match(r'otro:\s*([^;]+)', l['observacion'])] if m), 'otro: proceso')
cruce = wb.create_sheet('Proceso_x_problema'); cruce.append(['proceso'] + PROBLEMAS + ['total'])
cp = Counter((l['proceso'], l['problema']) for l in lect.values())
for pr in PROCESOS:
    fila = [cp[(pr, pb)] for pb in PROBLEMAS]; cruce.append([pr] + fila + [sum(fila)])
av = wb.create_sheet('Avisos'); av.append(['aviso']); [av.append([a]) for a in avisos]

destino = BASE / 'consolidado' / (sys.argv[1] if len(sys.argv) > 1 else 'matriz_lectura_IA.xlsx')
wb.save(destino)
print(f'leídas {len(lect)}/{len(corpus)} | avisos {len(avisos)} | bloques incompletos: {dict(sorted(por_bloque.items())) if len(por_bloque) < 15 else len(por_bloque)}')
print('->', destino)
