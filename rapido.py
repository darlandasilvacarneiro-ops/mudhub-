import os, sys
import gar_py as gar

G, PASTA, OUT = 'dataS.gar', 'saida', 'dataS_novo.gar'

ar = gar.open_gar(G)
alt = []
for e in ar.files():
    p = os.path.join(PASTA, e.name)
    if os.path.isfile(p) and os.path.getsize(p) != e.size:
        alt.append(e.name)

extra = [a.replace('\\', '/').lstrip('/') for a in sys.argv[1:]]
only = alt + [x for x in extra if x not in alt]

print('Mudaram de tamanho:', len(alt))
print('Extras informados :', len(extra))
for n in only:
    print('  ', n)
print(gar.repack(G, PASTA, OUT, only=only))
