"""Pasa GUIONES/guion_es.py a GUIONES/tramos_voz.json (lo que leen gen_voces.py y armar.py).
Uso: ~/videowipe/.venv/bin/python guion_a_tramos.py"""
import importlib.util, json, os
R = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('g', f'{R}/GUIONES/guion_es.py'); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
out = {v: [{'ini': ini, 'sp': sp, 'txt': txt, 'voz': g.V[g.REPARTO[v][sp]]} for ini, sp, txt in lineas] for v, lineas in g.G.items()}
json.dump(out, open(f'{R}/GUIONES/tramos_voz.json', 'w'), ensure_ascii=False, indent=0)
print({v: len(t) for v, t in out.items()}, 'caracteres:', sum(len(x['txt']) for t in out.values() for x in t))
