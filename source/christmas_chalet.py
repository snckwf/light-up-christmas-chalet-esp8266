"""Baita di Natale su sezione di tronco: PEZZI DA STAMPARE - Massimiliano Sandrin, eMGi.it. Unita': mm.
Uso:  python christmas_chalet.py [tronco prato pini baita provini]     (senza nomi: tutto; rocce, pietre e parti piccole sono in prato e baita)
Le superfici organiche (corteccia, terreno, rocce, palchi dei pini) vengono da superfici_blender.npz, gia'
calcolate: qui non serve Blender.
Pezzi meccanici: CadQuery (STL + STEP); lo script si richiama da solo con l'interprete CQ_PY.
Uscite: ../stl/<colore>/*.stl, ../step/*.step, assieme.json (posizioni), led.json (LED)."""
import json, math, os, subprocess, sys
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); STL = os.path.join(QUI, '..', 'stl'); STEP = os.path.join(QUI, '..', 'step')
CQ_PY = os.environ.get('CQ_PY', sys.executable)      # interprete Python con CadQuery; servono anche numpy, trimesh, manifold3d

# ==================== PARAMETRI (mm) ====================
SBALZO = 1.15                     # tangente dello sbalzo massimo (1,15 = 49 gradi dalla verticale)
G_INNESTO = 0.2                   # gioco per lato degli innesti
G_PRATO = 0.4                     # gioco per lato prato / tronco
# tronco
Z_APPOGGIO = 42.0                 # quota del gradino dove appoggia il prato
SP_ANELLO = 2.0                   # spessore anello_legno
FONDO = 2.4
PARETE_TRONCO = 3.2               # parete minima nel punto piu' sottile della corteccia
F_GRADINO = 0.83                  # raggio interno del gradino / raggio del tronco
# elettronica
MF = (90, 70); MF_FORI = (86, 66); MF_POS = (-38, -12)      # basetta millefori e interassi dei fori (misura la tua)
PCA = (62.5, 25.4); PCA_FORI = (55.9, 19.05); PCA_POS = (48, -12)   # modulo PCA9685, montato lungo y
H_COLONNINA = 6.0; D_COLONNINA = 6.5; D_VITE_M2 = 1.7      # viti M2 autofilettanti
# piastrina posteriore
PIASTRA = (60, 28, 3.0); PIASTRA_Z = 23.0
FORO_USB = 12.4                   # presa USB-C da pannello M12: misura la tua
FORO_INT = (13.6, 9.2)            # interruttore KCD11 10x15 (dichiarato 13,5 x 9: misura il tuo)
SP_INT = 1.8                      # spessore del pannello sotto le alette dell'interruttore
X_USB, X_INT = 15.0, -15.0
FIN = (22, 20)                    # finestre nel tronco dietro presa e interruttore
# fotoresistenza GL5528 sul fianco sinistro del tronco, montata da dentro contro una battuta
D_LDR = 5.4; H_LDR = 2.2; FORO_LDR = 4.4; RIENTRO_LDR = 2.5; Z_LDR = 18.0; ANG_LDR = (172, 206)   # sede, corpo, foro a vista, rientro, quota, settore dove cercare la piega
# pini
SP_CHIOMA = 1.2                   # spessore del guscio verde
D_PASSACAVO = 5.4
D_LED3 = 3.2; D_BORDO3 = 3.8; L_LED3 = 4.3; SPAZIO_LED = 9.0          # LED 3 mm: foro, bordino, altezza, spazio dietro il bordino
D_LED5 = 5.3; D_BORDO5 = 5.8; DIST_BIANCHI = 12.0
Z_DISCO = 3.5; SP_DISCO = 1.6     # disco dell'asta (dalla quota di base della chioma)
R_SPIGA = 4.2; PIATTO_SPIGA = 3.3; H_SPIGA = 10.0
R_PIEDE = 6.5; PIATTO_PIEDE = 5.3; H_PIEDE = 14.0
N_LED = 26; N_DAVANTI = 16        # colorati per pino, quanti nella meta' davanti
COLORI_LED = ['rosso', 'giallo', 'blu', 'verde', 'bianco']
# baita
F_DENTRO = 0.3                    # piano interno delle pareti rispetto all'asse dei tronchi: fughe = 0,8 mm
SP_FINESTRA = 0.8
FUGA = 0.8
AFFONDO_FARO = 1.9; EL_FARO = 34                # bordino del faretto sotto la superficie della neve
# faretti: x, y, sy, tipo, colore (dal disegno della scena)
NASCONDIGLI = [(-114, -62, 14, 8, 12, "roccia", "giallo"), (-80, -90, 18, 8, 13, "neve", "rosso"), (-42, -108, 14, 7, 12, "roccia", "bianco"),
               (24, -111, 15, 7, 12, "roccia", "giallo"), (64, -100, 19, 8, 13, "neve", "bianco"), (100, -76, 15, 8, 12, "roccia", "rosso"), (122, -40, 18, 9, 13, "neve", "giallo")]
PINI = [('sx', -76, 33, 146, 50, 20, 180), ('dietro', 0, 112, 228, 70, 34, 90), ('dx', 75, 34, 138, 50, 20, 0)]   # nome, x, y, altezza, raggio, tronco, angolo del piatto

S_ = np.load(os.path.join(QUI, 'superfici_blender.npz'))
LOG_A, LOG_B, LOG_H, SNOW_F, BS, HX, HY, HW, HD, HWALL, ROOF_K, PAD = [float(v) for v in S_['param']]
TAU = 2 * math.pi
ZT = LOG_H - SP_ANELLO            # faccia superiore del tronco marrone
ZB = LOG_H + PAD; ZF = ZB + 3 * BS                 # base e pavimento della baita
X0, X1, Y0, Y1 = HX - HW / 2 * BS, HX + HW / 2 * BS, HY - HD / 2 * BS, HY + HD / 2 * BS       # assi delle pareti
ZCOLMO = ZF + (HWALL + HW / 2 * ROOF_K) * BS
ZR0 = ZCOLMO + 1.2 * BS           # colmo del sotto del tetto: z = ZR0 - ROOF_K*|x-HX|
SP_TETTO = 2.4 * BS; COSK = 1 / math.sqrt(1 + ROOF_K ** 2)
OY0, OY1 = Y0 - 14 * BS, Y1 + 7 * BS; LFALDA = (HW / 2 + 8.5) * BS
CX, CY = HX + 20 * BS, HY + 8 * BS  # comignolo
ZC = ZF + (HWALL + HW / 2 * ROOF_K - 20 * ROOF_K) * BS
LED_CAMINO = [(HX - 14, HY + 6, 'rosso'), (HX, HY - 5, 'giallo'), (HX + 14, HY + 6, 'arancio')]
YP = float(S_['R'][360]) - 1 + 0.2  # piano di appoggio della piastrina posteriore
ZB2 = ZF + 32 * BS; HB = (HW / 2 - 9) * BS         # balcone: quota e mezza larghezza
PIN = {n: dict(x=x, y=y, zb=float(S_['pino%d_z0' % i]) + tr, z0=float(S_['pino%d_z0' % i]), hc=H - tr, Rb=Rb, tr=tr, i=i, ang=a) for i, (n, x, y, H, Rb, tr, a) in enumerate(PINI)}

def carica(f, vuoto):
    p = os.path.join(QUI, f); return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else vuoto
def registra(voci):
    """aggiorna assieme.json: nome -> colore, matrice 4x4 (pezzo come stampato -> assieme)"""
    A = {v['nome']: v for v in carica('assieme.json', [])}
    for v in voci: A[v['nome']] = v
    json.dump(sorted(A.values(), key=lambda v: (v['colore'], v['nome'])), open(os.path.join(QUI, 'assieme.json'), 'w', encoding='utf-8'), indent=1)

# =====================================================================================================
#                                  PEZZI MECCANICI (CadQuery)
# =====================================================================================================
def parte_cq(gruppi):
    import cadquery as cq
    voci = []
    def box(x0, x1, y0, y1, z0, z1): return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
    def cil(x, y, z0, z1, r): return cq.Workplane('XY', origin=(x, y, z0)).circle(r).extrude(z1 - z0)
    def salva(o, nome, colore, rot=None, assieme=True, tol=.03):
        """rot = (asse, gradi): rotazione da assieme a piatto di stampa"""
        p = o; M = np.eye(4)
        if rot:
            p = p.rotate((0, 0, 0), rot[0], rot[1]); a = np.array(rot[0], float); t = math.radians(rot[1])
            K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); M[:3, :3] = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
        b = p.val().BoundingBox(); d = (-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin); p = p.translate(d); M[:3, 3] = d
        os.makedirs(os.path.join(STL, colore), exist_ok=True); os.makedirs(STEP, exist_ok=True)
        cq.exporters.export(p, os.path.join(STL, colore, nome + '.stl'), tolerance=tol, angularTolerance=.15); cq.exporters.export(p, os.path.join(STEP, nome + '.step'))
        voci.append(dict(nome=nome, file=f'{colore}/{nome}.stl', colore=colore, matrice=np.linalg.inv(M).round(6).tolist(), assieme=assieme))
        print('cq', nome, [round(v, 1) for v in (b.xlen, b.ylen, b.zlen)], 'solidi', p.solids().size(), 'valido', p.val().isValid())
    if 'tronco' in gruppi:
        w, h, s = PIASTRA; zc = PIASTRA_Z
        # nel piano XY: x, z dell'assieme; faccia a vista verso l'alto
        p = cq.Workplane('XY').rect(w, h).extrude(s).edges('|Z').fillet(3).faces('>Z').edges().chamfer(.8)
        p = p.cut(cil(X_USB, 0, -1, s + 1, FORO_USB / 2))
        p = p.cut(box(X_INT - FORO_INT[0] / 2, X_INT + FORO_INT[0] / 2, -FORO_INT[1] / 2, FORO_INT[1] / 2, -1, s + 1))
        # sede ribassata da dietro per le alette: soffitto a gradino, ponte di 2 mm
        p = p.cut(box(X_INT - FORO_INT[0] / 2 - 2, X_INT + FORO_INT[0] / 2 + 2, -FORO_INT[1] / 2 - 2, FORO_INT[1] / 2 + 2, -1, s - SP_INT))
        for z in (-9.5, 9.5):
            p = p.cut(cil(0, z, -1, s + 1, 1.65)).cut(cq.Workplane('XY', origin=(0, z, s - 1.7)).circle(1.65).workplane(offset=1.8).circle(3.4).loft())
        # assieme: x -> x, y -> z, z -> +y (specchio evitato: rotazione +90 su X porta z in -y, quindi si gira anche di 180 su Z)
        o = p.rotate((0, 0, 0), (0, 0, 1), 180).rotate((0, 0, 0), (1, 0, 0), -90)      # (x,y,z)->(-x, z, y)... vedi sotto
        # (x,y,z) --rotZ180--> (-x,-y,z) --rotX-90--> (-x, z, y): la x si specchia, quindi USB e interruttore sono gia' scambiati: correggo
        p2 = p.rotate((0, 0, 0), (0, 0, 1), 180); o = p2.rotate((0, 0, 0), (0, 0, 1), 180).rotate((0, 0, 0), (0, 0, 1), 0)
        q = p.mirror('YZ')                                                              # x -> -x prima della rotazione
        o = q.rotate((0, 0, 0), (0, 0, 1), 180).rotate((0, 0, 0), (1, 0, 0), -90).translate((0, YP, zc))
        salva(o, 'piastrina_retro', 'marrone', ((1, 0, 0), 90))
    if 'pini' in gruppi:
        calc = carica('_calcoli.json', {})
        for n, c in calc['pini'].items():
            P = PIN[n]; zd = P['zb'] + Z_DISCO; a = math.radians(P['ang'])
            d = cq.Workplane('XY', origin=(0, 0, 0)).polyline([tuple(v) for v in c['disco']]).close().extrude(SP_DISCO)
            z1 = H_SPIGA + .4
            m = cil(0, 0, 0, z1 + 9, 6.8).union(cq.Workplane('XY', origin=(0, 0, z1 + 9)).circle(6.8).workplane(offset=5).circle(3.5).loft())
            ztop = c['bianchi'][-1][2] - zd - 2.6
            m = m.union(cil(0, 0, z1 + 9, ztop - 1, 3.5))
            foro = cil(0, 0, -1, z1 + 5.5, R_SPIGA + G_INNESTO).union(cq.Workplane('XY', origin=(0, 0, z1 + 5.5)).circle(R_SPIGA + G_INNESTO).workplane(offset=4.2).circle(.3).loft())
            tag = box(PIATTO_SPIGA + G_INNESTO, 9, -9, 9, -1, z1 - .2).rotate((0, 0, 0), (0, 0, 1), P['ang'])
            d = d.union(m).cut(foro.cut(tag))
            fin = cq.Workplane('XZ', origin=(0, 12, 0)).polyline([(-3, z1), (3, z1), (3, z1 + 5), (0, z1 + 8), (-3, z1 + 5)]).close().extrude(24)
            d = d.cut(fin)
            for j, (bx, by, bz) in enumerate(c['bianchi']):
                h = bz - zd; q = (bx - P['x'], by - P['y'])          # h = sotto del LED (bordino)
                if j == 0:              # LED basso: colonnina dal disco, aperta di lato per i reofori
                    d = d.union(cil(*q, 0, h + 1.4, 4.2)).cut(cil(*q, 3, h + 1, 1.8))
                    d = d.cut(cq.Workplane('YZ', origin=(q[0], 0, 0)).polyline([(-1.8, 2.5), (1.8, 2.5), (1.8, h - 3.4), (0, h - 1.6), (-1.8, h - 3.4)]).close().extrude(6))
                elif j < len(c['bianchi']) - 1:
                    s1 = cq.Workplane('XY', origin=(0, 0, h - 11.0)).circle(2.8).workplane(offset=9.5).center(*q).circle(4.2).loft()
                    d = d.union(s1).union(cil(*q, h - 1.5, h + 1.4, 4.2))
                    d = d.cut(cil(*q, h - 8, h + 1, 1.8).cut(cil(0, 0, h - 9, h + 2, 2.6)))
                else:
                    d = d.union(cq.Workplane('XY', origin=(0, 0, h - 4)).circle(3.5).workplane(offset=2).circle(4.2).loft()).union(cil(0, 0, h - 2, h + 1.4, 4.2))
                    d = d.cut(cil(0, 0, h - 6, h + 1, 1.8)).cut(cq.Workplane('XZ', origin=(0, 0, 0)).polyline([(-1.8, h - 8), (1.8, h - 8), (1.8, h - 3.8), (0, h - 2), (-1.8, h - 3.8)]).close().extrude(6))
                d = d.cut(cil(*q, h, h + 5, D_BORDO5 / 2 + .2))
            salva(d.translate((P['x'], P['y'], zd)), f'pino_{n}_asta_led', 'bianco', tol=.05)
    if 'baita' in gruppi:
        # basamento con gradino, cordolo di centraggio e 3 sedi per i LED tremolanti
        b = box(X0 - 3 * BS, X1 + 3 * BS, Y0 - 3 * BS, Y1 + 3 * BS, ZB - 6 * BS, ZF).edges('|Z').fillet(1.5).faces('>Z').edges().chamfer(.8)
        g = box(HX - 10.5 * BS, HX + 10.5 * BS, Y0 - 9 * BS, Y0 - 2 * BS, ZB - 6 * BS, ZB + 2.4 * BS).edges('|Z').fillet(1.2).faces('>Z').edges().chamfer(.8)
        li = F_DENTRO + G_INNESTO
        cord = box(X0 + li, X1 - li, Y0 + li, Y1 - li, ZF - 1, ZF + 2.5).edges('|Z').fillet(.6).cut(box(X0 + li + 1.6, X1 - li - 1.6, Y0 + li + 1.6, Y1 - li - 1.6, ZF - 2, ZF + 3))
        b = b.union(g).union(cord)
        for x, y, _ in LED_CAMINO: b = b.cut(cil(x, y, ZF - 1.5, ZF + 5, D_BORDO5 / 2 + .2)).cut(cil(x, y, ZB - 9, ZF, 1.8))
        salva(b, 'basamento_baita', 'grigio')
        # comignolo: spina quadra nel foro della falda, spalla inclinata; si stampa capovolto
        zt = ZC + 23 * BS; m = 5 * BS; mc = 6.2 * BS; ps = 4.0
        c = box(CX - m, CX + m, CY - m, CY + m, ZC - 12, zt - .1).edges('|Z').fillet(.8)
        c = c.union(box(CX - mc, CX + mc, CY - mc, CY + mc, zt - 3 * BS, zt).edges('|Z').fillet(.8))
        def sotto(dz):   # semispazio sotto il piano superiore della falda destra + dz
            f = lambda x: ZR0 + SP_TETTO / COSK + dz - ROOF_K * (x - HX)
            return cq.Workplane('XZ', origin=(0, CY + 20, 0)).polyline([(CX - 20, f(CX - 20)), (CX + 20, f(CX + 20)), (CX + 20, ZC - 60), (CX - 20, ZC - 60)]).close().extrude(40)
        c = c.cut(sotto(.1)).union(box(CX - ps, CX + ps, CY - ps, CY + ps, ZC - 2.6, ZC + 12).edges('|Z').fillet(.6))
        salva(c, 'comignolo', 'grigio', ((1, 0, 0), 180))
        # tetto a due falde in un pezzo, stampato in piedi sulla facciata
        f = lambda x: ZR0 - ROOF_K * abs(x - HX); L = LFALDA; nx, nz = ROOF_K * COSK * SP_TETTO, COSK * SP_TETTO
        prof = [(HX - L, f(HX - L)), (HX, ZR0), (HX + L, f(HX + L)), (HX + L + nx, f(HX + L) + nz), (HX, ZR0 + SP_TETTO / COSK), (HX - L - nx, f(HX - L) + nz)]
        t = cq.Workplane('XZ', origin=(0, OY1, 0)).polyline(prof).close().extrude(OY1 - OY0)
        for sg in (-1, 1):     # liste di centraggio dentro le pareti laterali, con invito a 45 gradi
            xe = HX + sg * (HW / 2 * BS - F_DENTRO - .3); xi = xe - sg * 2.2; a, bb = sorted((xe, xi)); zz = f(xe); y0, y1 = Y0 + F_DENTRO + .3, Y1 - F_DENTRO - .3
            li_ = cq.Workplane('YZ', origin=(a, 0, 0)).polyline([(y0, zz + 2.4), (y1, zz + 2.4), (y1, zz - 4), (y0 + 6.4, zz - 4)]).close().extrude(bb - a)
            t = t.union(li_)
        t = t.cut(box(CX - ps - G_INNESTO, CX + ps + G_INNESTO, CY - ps - G_INNESTO, CY + ps + G_INNESTO, ZC - 20, ZC + 30))
        salva(t, 'tetto', 'marrone', ((1, 0, 0), 90))
        # balcone, stampato con la ringhiera sul piatto
        yf = Y0 - 11 * BS; yb = Y0 - 3.0 - .15; h = lambda v: ZB2 + v * BS
        q = box(HX - HB, HX + HB, yf, yb, h(0), h(1.8)).union(box(HX - HB, HX + HB, yf, yf + 1.8 * BS, h(8), h(9.6)))
        nn = 17
        for i in range(nn):
            u = HX - HB + BS + i * (2 * HB - 2 * BS) / (nn - 1); q = q.union(box(u - .8 * BS, u + .8 * BS, yf, yf + 1.2 * BS, h(1.5), h(8.4)))
        for u in (-HB + 2 * BS, -12 * BS, 10 * BS, HB - 4 * BS):
            q = q.union(cq.Workplane('YZ', origin=(HX + u, 0, 0)).polyline([(yb - 7, h(.5)), (yb, h(.5)), (yb, h(-2.4)), (yb - 7 + 3.4, h(-2.4))]).close().extrude(2 * BS))
        for u in (-20, 14): q = q.union(box(HX + u, HX + u + 6, yb - .5, yb + 2.6, h(.1), h(1.7)))
        salva(q, 'baita_balcone', 'marrone', ((1, 0, 0), -90 + 180))
        lc = min(HB - .4, (ZR0 - h(9.6) - 1.8 - .5) / ROOF_K)          # la neve si ferma prima della falda
        nc = box(HX - lc, HX + lc, yf + .1, yf + 2.4, h(9.6), h(9.6) + 1.8).edges('|X and >Z').fillet(.7)
        salva(nc, 'neve_corrimano', 'bianco')
    if 'provini' in gruppi:
        def provino(nome, colore, sp):
            l, w = 24, 30; o = None
            for i, s in enumerate(sp):
                t = box(i * l, (i + 1) * l, 0, w, 0, s); o = t if o is None else o.union(t)
            L = l * len(sp)
            o = o.union(box(0, L, 0, 9, 0, 2.0)).union(box(L, L + 14, 0, w, 0, 3.0)).union(box(0, 2, 0, w, 0, 2.0))
            for i in (1, 2): o = o.union(box(i * l - .6, i * l + .6, 0, w, 0, 2.0))
            o = o.edges('|Z').edges('<X or >X').fillet(2)
            for i, s in enumerate(sp):
                o = o.union(cq.Workplane('XY', origin=(i * l + l / 2, 4.6, 1.9)).text(f'{s:.1f}', 6, .7, font='Arial', kind='bold'))
                o = o.cut(cil(i * l + l / 2 + 6, w - 6, -1, 5, D_LED3 / 2))
            o = o.cut(cil(L + 7, 8, -1, 5, D_LED5 / 2)).cut(cil(L + 7, 8, 1.6, 5, D_BORDO5 / 2 + .2)).cut(cil(L + 7, 21, -1, 5, D_LED3 / 2)).cut(cil(L + 7, 21, 1.8, 5, D_BORDO3 / 2 + .2))
            if colore == 'marrone':          # sede della fotoresistenza GL5528, come nel tronco
                h = RIENTRO_LDR + H_LDR + 2; o = o.union(box(L + 13, L + 25, 0, 12, 0, h).edges('|Z').fillet(1.5)).cut(cil(L + 19, 6, -1, h + 1, FORO_LDR / 2)).cut(cil(L + 19, 6, RIENTRO_LDR, h + 1, D_LDR / 2))
            salva(o, nome, colore, assieme=False)
        provino('provino_verde', 'verde', (1.0, 1.2, 1.6)); provino('provino_marrone', 'marrone', (.6, .8, 1.0))
    registra(voci)

if '--cq' in sys.argv:
    parte_cq(sys.argv[sys.argv.index('--cq') + 1:]); sys.exit()

# =====================================================================================================
#                                  PEZZI ORGANICI (manifold3d)
# =====================================================================================================
import trimesh, manifold3d as m3
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree
MF_ = m3.Manifold
_CS = m3.CrossSection
def CS(cont):
    q = [np.asarray(c, float) for c in cont]                 # contorni sempre antiorari
    return _CS([c if (c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]).sum() > 0 else c[::-1] for c in q])
def seg(r): return int(max(24, min(96, 4 * round(TAU * r / .5 / 4))))
terr = RegularGridInterpolator((S_['gy'], S_['gx']), S_['gz'], bounds_error=False, fill_value=LOG_H)
def zt_(x, y): return float(terr((y, x)))

def man(V, F):
    t = trimesh.Trimesh(np.asarray(V, float), np.asarray(F), process=False)
    if t.volume < 0: t.invert()
    m = MF_(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    assert m.status() == m3.Error.NoError and m.volume() > 0, m.status()
    return m
def tri(m):
    g = m.to_mesh(); return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)
def unione(l): return MF_.batch_boolean(list(l), m3.OpType.Add)
def box(x0, x1, y0, y1, z0, z1): return MF_.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cil(p, q, r, r2=None):
    p, q = np.array(p, float), np.array(q, float); d = q - p; L = np.linalg.norm(d); d /= L
    a = np.cross(d, [0, 0, 1.]) if abs(d[2]) < .99 else np.array([1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a)
    return MF_.cylinder(L, r, r if r2 is None else r2, seg(max(r, r2 or 0))).transform(np.column_stack([a, b, d, p]))
def prisma(pts, z0, z1):
    c = CS([np.asarray(pts, float)]) if not isinstance(pts, _CS) else pts
    return MF_.extrude(c, z1 - z0).translate([0, 0, z0])
def polare(r, z, c=(0, 0)):
    """solido stellato: r[k, i] raggio alla riga k e angolo i; z[k] oppure z[k, i]"""
    K, N = r.shape; t = np.arange(N) * TAU / N; z = np.broadcast_to(np.asarray(z, float).reshape(K, -1), (K, N))
    V = np.column_stack([(c[0] + r * np.cos(t)).ravel(), (c[1] + r * np.sin(t)).ravel(), z.ravel()])
    V = np.vstack([V, [c[0], c[1], z[0].mean()], [c[0], c[1], z[-1].mean()]]); i = np.arange(N); j = (i + 1) % N; F = []
    for k in range(K - 1):
        a, b = k * N, (k + 1) * N; F += [np.column_stack([a + i, a + j, b + j]), np.column_stack([a + i, b + j, b + i])]
    F += [np.column_stack([np.full(N, K * N), j, i]), np.column_stack([np.full(N, K * N + 1), (K - 1) * N + i, (K - 1) * N + j])]
    return man(V, np.vstack(F))
def rilievo(us, zs, f, g, mappa):
    """solido tra due superfici w=f(u,z) (fuori) e w=-g(u,z) (dentro); mappa(u, w, z) -> xyz"""
    nz, nu = f.shape; U, Z = np.meshgrid(us, zs); A = np.column_stack(mappa(U.ravel(), f.ravel(), Z.ravel())); B = np.column_stack(mappa(U.ravel(), -g.ravel(), Z.ravel())); n = nz * nu
    I = np.arange(n).reshape(nz, nu); a, b, c, d = I[:-1, :-1].ravel(), I[:-1, 1:].ravel(), I[1:, 1:].ravel(), I[1:, :-1].ravel()
    F = [np.column_stack([a, b, c]), np.column_stack([a, c, d]), n + np.column_stack([a, c, b]), n + np.column_stack([a, d, c])]
    bordo = np.concatenate([I[0, :-1], I[:-1, -1], I[-1, :0:-1], I[:0:-1, 0]]); nx = np.roll(bordo, -1)
    F += [np.column_stack([bordo, n + bordo, n + nx]), np.column_stack([bordo, n + nx, nx])]
    return man(np.vstack([A, B]), np.vstack(F))
def inviluppo(f, dz, su=True):
    """limita lo sbalzo: f(z) >= f(z') - SBALZO*(z'-z) per z' > z (su=True) lungo l'asse 0"""
    f = f.copy(); p = SBALZO * dz
    for k in range(len(f) - 2, -1, -1): f[k] = np.maximum(f[k], f[k + 1] - p) if su else np.minimum(f[k], f[k + 1] + p)
    return f

VOCI = []
def aggiungi(nome, colore, m, rot=None, semplifica=.012, assieme=True):
    """m in coordinate dell'assieme; rot 3x3 = da assieme a piatto di stampa"""
    if semplifica: m = m.simplify(semplifica)
    pezzi = [p for p in m.decompose() if p.volume() > .5]
    m = pezzi[0] if len(pezzi) == 1 else unione(pezzi)
    M = np.eye(4); M[:3, :3] = np.eye(3) if rot is None else rot
    p = m.transform(M[:3]); b = p.bounding_box(); d = [-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]]; M[:3, 3] = d; p = p.translate(d)
    os.makedirs(os.path.join(STL, colore), exist_ok=True); t = tri(p); t.export(os.path.join(STL, colore, nome + '.stl'))
    r = trimesh.load(os.path.join(STL, colore, nome + '.stl')); fn = r.face_normals; zc = r.triangles_center[:, 2]
    male = (fn[:, 2] < -.80) & (r.triangles[:, :, 2].max(1) > .1); base = r.area_faces[(fn[:, 2] < -.99) & (zc < .05)].sum()
    print(f'{nome:26s} chiuso={r.is_watertight} corpi={len(pezzi)} dim={np.round(r.extents, 1)} vol={r.volume / 1000:.1f}cm3 tri={len(r.faces)} appoggio={base:.0f} mm2, sbalzi>53gradi={r.area_faces[male].sum():.0f} mm2')
    VOCI.append(dict(nome=nome, file=f'{colore}/{nome}.stl', colore=colore, matrice=np.linalg.inv(M).round(6).tolist(), assieme=assieme))
    return m
def cadquery(g):
    r = subprocess.run([CQ_PY, os.path.abspath(__file__), '--cq', g], capture_output=True, text=True); print(r.stdout, r.stderr[-1500:] if r.returncode else '')
    assert r.returncode == 0

NTH = 720; TH = np.arange(NTH) * TAU / NTH; COS, SIN = np.cos(TH), np.sin(TH)
RT = S_['R'][::2]; P_ = S_['terreno']; BORDO = P_[-1, :, :2]                     # contorno esatto della neve
SAGOMA = CS([BORDO])
def sasso_m(i): return man(S_['m%03dv' % i], S_['m%03df' % i])
NOMI = [str(n) for n in S_['nomi']]

# ---------------- TRONCO ----------------
def g_tronco():
    z = S_['cort_z']; c = S_['cort_r']; k = z <= ZT + 1e-6
    corpo = polare(c[k], z[k])
    rmin = c[:].min(0)[::2]; ri = np.minimum(RT - 9.8, rmin - PARETE_TRONCO)          # cavita'
    for _ in range(3): ri = np.minimum(ri, (np.roll(ri, 1) + np.roll(ri, -1)) / 2)
    rg = RT * F_GRADINO; h = (ri - rg).max() / 1.0
    zz = np.concatenate([[FONDO], np.linspace(Z_APPOGGIO - 2 - h, Z_APPOGGIO - 2, 14), [Z_APPOGGIO + 5]])
    rr = [ri] + [np.maximum(rg, ri - 1.0 * max(0, q - (Z_APPOGGIO - 2 - h))) for q in zz[1:-1]] + [rg]
    cav = polare(np.array(rr), zz)
    # riporto piano dietro la piastrina (60x28), smussato sotto, e sede davanti
    w, a = PIASTRA[0] / 2 + .6, PIASTRA[1] / 2 + .6; z0, z1 = PIASTRA_Z - a, PIASTRA_Z + a
    rip = prisma([(-w, 0), (w, 0), (w, z1), (-w, z1)], 0, 14)              # (x, z) estruso poi portato su y
    rip = rip.transform(np.array([[1, 0, 0, 0], [0, 0, 1, YP - 14], [0, 1, 0, 0]], float))   # det<0: manifold inverte da solo
    sm = prisma([(YP + 1, z0), (YP - .0, z0), (YP - 8, z0 - 8), (YP - 8, -1), (YP + 1, -1)], -w - 1, w + 1).transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    corpo = corpo + (rip - sm)
    sede = MF_.batch_hull([box(-w, w, YP, YP + .01, z0, z1), box(-w - 6, w + 6, YP + 6, YP + 6.01, z0, z1 + 6)])
    corpo = corpo - sede - cav
    # retro: niente gradino dietro la piastrina, le spine entrano dall'alto
    larg = 30
    pol = [(ri[i] * COS[i], ri[i] * SIN[i]) for i in range(NTH) if abs(COS[i] * ri[i]) <= larg and SIN[i] > 0]
    corpo = corpo - prisma([(larg, 95), *pol, (-larg, 95)], FONDO, ZT + 1)
    corpo = corpo - prisma(SAGOMA.offset(G_PRATO, m3.JoinType.Round), Z_APPOGGIO, ZT + 1)
    for x in (X_USB, X_INT):
        u, v = FIN[0] / 2, FIN[1] / 2; f = [(x - u, PIASTRA_Z - v), (x + u, PIASTRA_Z - v), (x + u, PIASTRA_Z + v - 7), (x + u - 7, PIASTRA_Z + v), (x - u + 7, PIASTRA_Z + v), (x - u, PIASTRA_Z + v - 7)]
        corpo = corpo - prisma(f, 0, 40).transform(np.array([[1, 0, 0, 0], [0, 0, 1, YP - 30], [0, 1, 0, 0]], float))
    for s in (-9.5, 9.5): corpo = corpo - cil((0, YP + 1, PIASTRA_Z + s), (0, YP - 8, PIASTRA_Z + s), 1.25)
    col = []
    for (cx, cy), (fx, fy) in ((MF_POS, MF_FORI), (PCA_POS, PCA_FORI[::-1])):
        for sx in (-.5, .5):
            for sy in (-.5, .5):
                p = (cx + sx * fx, cy + sy * fy); col.append((p, cil((*p, FONDO - 1), (*p, FONDO + 1.5), D_COLONNINA / 2 + 1.5, D_COLONNINA / 2) + cil((*p, FONDO - .5), (*p, FONDO + H_COLONNINA), D_COLONNINA / 2)))
    corpo = corpo + unione([c for _, c in col])
    for p, _ in col: corpo = corpo - cil((*p, FONDO + .8), (*p, FONDO + H_COLONNINA + 1), D_VITE_M2 / 2)
    # fotoresistenza: nella piega piu' profonda della corteccia sul fianco; colonna interna che arriva al fondo (si stampa senza supporti)
    n_ = c.shape[1]; g_ = 360 / n_; fz = abs(z - Z_LDR) <= 2.6; mn = c[fz].min(0); me = c[fz].mean(0); w_ = int(7 / g_)
    cand = [i for i in range(n_) if ANG_LDR[0] <= i * g_ <= ANG_LDR[1]]
    prof = lambda i: np.mean([me[(i + q) % n_] for q in range(-w_, w_ + 1)]) - np.mean([me[(i + q) % n_] for q in range(-int(1 / g_), int(1 / g_) + 1)])
    i = max(cand, key=prof); a = i * g_; m_ = int(math.degrees(2.4 / me[i]) / g_) + 1; rl = min(mn[(i + q) % n_] for q in range(-m_, m_ + 1)); d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); q0 = np.array([0, 0, Z_LDR])
    rs = rl - RIENTRO_LDR; Mz = np.array([[d[0], -d[1], 0, 0], [d[1], d[0], 0, 0], [0, 0, 1, 0]], float)
    corpo = corpo + box(rs - H_LDR - 2.0, rl - .8, -5.5, 5.5, FONDO - .5, Z_LDR + 5.5).transform(Mz)
    corpo = corpo - cil(q0 + d * (rs - .01), q0 + d * (rl + 12), FORO_LDR / 2) - cil(q0 + d * (rs - 14), q0 + d * rs, D_LDR / 2)
    L = carica('led.json', {}); L['ldr'] = dict(p=(q0 + d * rs).tolist(), d=d.tolist(), angolo=a); json.dump(L, open(os.path.join(QUI, 'led.json'), 'w'), indent=1)
    print('fotoresistenza a', round(a, 1), 'gradi, piega profonda', round(float(prof(i)), 2), 'bordo r', round(float(rl), 1), 'cavita r', round(float(ri[(i // 2) % NTH]), 1))
    aggiungi('tronco_base', 'marrone', corpo, semplifica=.03)
    # anello di legno chiaro con il rilievo degli anelli
    ra = c[(z >= ZT) & (z <= LOG_H - .4)][:, ::2]; ra = np.minimum.accumulate(ra, 0)[-1]    # bordo esterno: verticale, dentro la corteccia
    est = c[np.argmin(abs(z - ZT))][::2]; ra = np.minimum(ra, est)
    bs = np.asarray(SAGOMA.offset(G_PRATO, m3.JoinType.Round).to_polygons()[0]); tb = np.unwrap(np.arctan2(bs[:, 1], bs[:, 0])); o = np.argsort(tb % TAU)
    rb = np.interp(TH, (tb % TAU)[o], np.hypot(bs[:, 0], bs[:, 1])[o], period=TAU)
    J = 40; hh = RegularGridInterpolator((S_['anelli_f'], np.arange(NTH + 1)), np.column_stack([S_['anelli_h'], S_['anelli_h'][:, :1]]), bounds_error=False, fill_value=None)
    V = []; F = []; i = np.arange(NTH); j = (i + 1) % NTH
    for q in range(J + 1):
        r = rb + (ra - rb) * q / J; e = min(q, J - q) / J; h_ = hh(np.column_stack([np.clip(r / (RT - 4), .7, 1.06), i])) - .5 * (e == 0)
        V.append(np.column_stack([r * COS, r * SIN, LOG_H + h_]))
    V += [np.column_stack([ra * COS, ra * SIN, np.full(NTH, ZT)]), np.column_stack([rb * COS, rb * SIN, np.full(NTH, ZT)])]; K = J + 3
    for q in range(K):
        a, b = q * NTH, ((q + 1) % K) * NTH; F += [np.column_stack([a + i, b + i, b + j]), np.column_stack([a + i, b + j, a + j])]
    aggiungi('anello_legno', 'legno_chiaro', man(np.vstack(V), np.vstack(F)), semplifica=.02)
    print('larghezza minima anello', round(float((ra - rb).min()), 2), ' parete minima tronco', round(float((rmin - ri).min()), 2))
    cadquery('tronco')

# ---------------- ROCCE e PRATO ----------------
def terreno_pieno():
    J = P_.shape[0]; V = [np.array([[0, 0, float(S_['terreno0'])]])] + [P_[j] for j in range(J)] + [np.column_stack([BORDO, np.full(NTH, Z_APPOGGIO)]), np.array([[0, 0, Z_APPOGGIO]])]
    i = np.arange(NTH); j = (i + 1) % NTH; F = [np.column_stack([np.zeros(NTH, int), 1 + i, 1 + j])]
    for q in range(J): a = 1 + q * NTH; b = a + NTH; F += [np.column_stack([a + i, b + i, b + j]), np.column_stack([a + i, b + j, a + j])]
    a = 1 + J * NTH; F.append(np.column_stack([a + i, np.full(NTH, a + NTH), a + j]))
    return man(np.vstack(V), np.vstack(F))
FUORI = box(-200, 200, -200, 200, 0, LOG_H + .7) - prisma(SAGOMA, -1, 100)          # sopra l'anello di legno: niente neve ne' rocce
def rocce(base):
    """lista (nome, manifold tagliato piatto sotto, quota di taglio)"""
    out = []; gr = []; i = 0
    while i < len(NOMI):
        if NOMI[i] == 'roccia':
            l = [sasso_m(i)]
            if NOMI[i + 1] == 'roccia_p': l.append(sasso_m(i + 1))
            gr.append(l)
        i += 1
    for n, l in enumerate(gr, 1):
        b = l[0].bounding_box(); h = b[5] - b[2]; zc = (b[2] + b[5]) / 2 - .10 * h; tutto = unione(l)       # taglio poco sotto la mezzeria
        sez = tutto.slice(zc); pol = max(sez.to_polygons(), key=lambda c: abs((c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]).sum())); sez = CS([pol])
        q = max(min(zt_(x, y) for x, y in pol) - 1.0, Z_APPOGGIO + 1.6, zc - .32 * h)                      # sotto: fianchi verticali, nessuno sbalzo
        vista = prisma((tutto - base).project(), -10, 300)                    # solo cio' che esce dalla neve: la sede non resta scoperta a monte
        m = (tutto.trim_by_plane([0, 0, 1], zc - .02) + prisma(sez, q, zc)) ^ vista
        m = max((m - FUORI).decompose(), key=lambda p: p.volume()); out.append((f'roccia_{n}', m, q))
    return out
def pietre(base):
    out = []
    for i, n in enumerate(NOMI):
        if n == 'pietra_sentiero':
            m = sasso_m(i); s = (m - base).project(); m = m ^ prisma(s, -10, 300); b = m.bounding_box(); x, y = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2
            q = min(zt_(px, py) for px, py in ((b[0], y), (b[3], y), (x, b[1]), (x, b[4]))) - 1.6
            m = m.trim_by_plane([0, 0, 1], (b[2] + b[5]) / 2) + prisma(s, q, (b[2] + b[5]) / 2 + .02); out.append((m - FUORI, q, s))
    return out
def faretti(rc):
    """posizione, direzione e fori dei 7 faretti; la base del LED sta AFFONDO_FARO sotto la neve"""
    out = []; solidi = unione([m for _, m, _ in rc])
    for x, y, sx, sy, sz, tipo, col in NASCONDIGLI:
        yy = y + sy + 2.2
        for _ in range(12):
            zs = zt_(x, yy); mira = np.array((x * .55, HY + 14, LOG_H + PAD + 40)); d = mira - (x, yy, zs + 3); h_ = np.hypot(d[0], d[1]); d[2] = max(d[2], h_ * math.tan(math.radians(EL_FARO))); d /= np.linalg.norm(d)
            p = np.array((x, yy, zs - AFFONDO_FARO)); led = cil(p, p + d * 9, D_BORDO3 / 2 + .5)
            if (led ^ solidi).volume() < 1e-3: break
            yy += .7
        out.append(dict(p=p.tolist(), d=d.tolist(), colore=col))
    return out
def g_prato():
    base = terreno_pieno(); rc = rocce(base); pt = pietre(base); fa = faretti(rc)
    m = base
    for q, n in enumerate(NOMI):
        if n != 'cumulo': continue
        cu = sasso_m(q); vv = np.asarray(cu.to_mesh().vert_properties)[:, :3]; c = vv.mean(0); m = m + cu.trim_by_plane([0, 0, 1], Z_APPOGGIO)
        fuori = cu - prisma(SAGOMA, 0, 200)
        if fuori.volume() > .5:              # il cumulo sporge dal bordo: raccordo a 45 gradi sotto
            u = c[:2] / np.linalg.norm(c[:2]); est = (vv[:, :2] @ u).max(); R0 = np.interp(np.arctan2(u[1], u[0]) % TAU, TH, np.hypot(*BORDO.T)); zz = LOG_H + 1.0
            bassi = vv[vv[:, 2] < c[2] + 1]; piede = bassi.copy(); lim = R0 - 2.0; ec = bassi[:, :2] @ u; k = np.minimum(1, lim / np.maximum(ec, 1)); piede[:, :2] = c[:2] + (bassi[:, :2] - c[:2]) * .55; ec = piede[:, :2] @ u
            piede[:, :2] -= np.outer(np.maximum(0, ec - lim), u); piede[:, 2] = zz
            m = m + MF_.hull_points(np.vstack([bassi, piede]))
            print('cumulo sporge di', round(est - R0, 1))
    tagli = []
    for n, r, q in rc:
        s = r.project().offset(.2, m3.JoinType.Round); tagli.append(prisma(s, q - .1, 140))
    for r, q, s in pt: tagli.append(prisma(s.offset(.15, m3.JoinType.Round), q - .1, 100))
    rg = lambda x, y: np.interp(math.atan2(y, x) % TAU, TH, RT) * (F_GRADINO - .06)
    for f in fa:
        p, d = np.array(f['p']), np.array(f['d']); e = p - d * 7; e[2] = max(e[2], Z_APPOGGIO + 6)
        tagli += [cil(p, p + d * 14, D_BORDO3 / 2 + .25), cil(p + d * 2.5, p + d * 9, D_BORDO3 / 2 + .25, 3.6), cil(p + d * .2, p - d * 7.5, 1.75), cil((e[0], e[1], Z_APPOGGIO - 1), (e[0], e[1], e[2] + 1.2), 3.0)]
        r = math.hypot(e[0], e[1]); r1 = rg(e[0], e[1])
        if r > r1:
            q = e[:2] * r1 / r; tagli.append(MF_.batch_hull([cil((*e[:2], Z_APPOGGIO - 1), (*e[:2], Z_APPOGGIO + 4), 3.0), cil((*q, Z_APPOGGIO - 1), (*q, Z_APPOGGIO + 4), 3.0)]))
        f['canale'] = [float(e[0]), float(e[1])]; f['quota'] = float(e[2])
    tagli += [box(X0 - 3 * BS - .25, X1 + 3 * BS + .25, Y0 - 3 * BS - .25, Y1 + 3 * BS + .25, ZB - 6 * BS - .1, 200),
              box(HX - 10.5 * BS - .25, HX + 10.5 * BS + .25, Y0 - 9 * BS - .25, Y0, ZB - 6 * BS - .1, 200), box(HX - 20, HX + 20, HY - 11, HY + 12, Z_APPOGGIO - 1, 200)]
    for n, P in PIN.items(): tagli.append(tronco_pino(n, .25, sede=True))
    if '--guscio' in sys.argv:      # variante di confronto: coni vuoti a 49 gradi sotto il prato
        T = unione(tagli); coni = []
        for ax in np.arange(-125, 126, 25.):
            for ay in np.arange(-115, 126, 25.):
                h = min(20, zt_(ax, ay) - 3 - Z_APPOGGIO)
                while h > 6:
                    c = cil((ax, ay, Z_APPOGGIO - .01), (ax, ay, Z_APPOGGIO + h), h * SBALZO, .2)
                    if h * SBALZO < 12.1 and (c ^ T).volume() < .01 and (c - prisma(SAGOMA.offset(-3), 0, 200)).volume() < .01: coni.append(c); break
                    h -= 1.5
        g = tri(m - T - FUORI - unione(coni)); print('guscio: coni', len(coni), 'volume', g.volume / 1000, g.is_watertight); return
    m = m - unione(tagli) - FUORI
    m = max(m.decompose(), key=lambda p: p.volume())
    aggiungi('prato_innevato', 'bianco', m, semplifica=.02)
    fili = unione([cil(np.array(f['p']) + np.array(f['d']) * .5, np.array(f['p']) - np.array(f['d']) * 8, 2.1) for f in fa] + [cil((*f['canale'], 0), (*f['canale'], f['quota'] + 1.4), 3.2) for f in fa])
    for n, r, q in rc: aggiungi(n, 'grigio', r - fili, semplifica=0)          # passaggio nascosto per i reofori dei faretti
    for k, (r, q, s) in enumerate(pt, 1): aggiungi(f'pietra_{k}', 'grigio', r, semplifica=0)
    L = carica('led.json', {}); L['faretti'] = fa; json.dump(L, open(os.path.join(QUI, 'led.json'), 'w'), indent=1)

# ---------------- PINI ----------------
def tronco_pino(n, g=0., sede=False):
    P = PIN[n]; tz = S_['pino%d_tz' % P['i']]; r = S_['pino%d_tr' % P['i']]; z0 = P['z0']; zs = P['tr'] + Z_DISCO; c = (P['x'], P['y'])
    k = tz < zs - .3; R_ = [np.full(72, R_PIEDE + g), r[0] + g] + ([r[0] + g] if False else []); Z_ = [-4.5 - (r[0].max() - R_PIEDE) - g * .4, -4.5 - g * .4]
    a = math.radians(P['ang']); rot = lambda m: m.rotate([0, 0, P['ang']]).translate([c[0], c[1], z0])
    zp = Z_[0]
    piede = MF_.cylinder(H_PIEDE + (g and .5), R_PIEDE + g, R_PIEDE + g, 72).translate([0, 0, zp - H_PIEDE - (g and .5)]) - box(PIATTO_PIEDE + g, 20, -20, 20, zp - H_PIEDE - 2, zp - 1.5)
    if sede:
        R_.append(np.maximum(r[0], r[tz < 8].max(0)) + g); Z_.append(30); m = polare(np.array(R_), Z_, c).translate([0, 0, z0])
        return m + rot(piede) + cil((*c, Z_APPOGGIO - 1), (*c, z0), 4.5)
    for q in np.where(k)[0]: R_.append(r[q]); Z_.append(tz[q])
    R_.append(r[k][-1]); Z_.append(zs); m = polare(np.array(R_), Z_, c).translate([0, 0, z0]) + rot(piede)
    sp = MF_.cylinder(H_SPIGA + .5, R_SPIGA, R_SPIGA, 72).translate([0, 0, zs - .5]) - box(PIATTO_SPIGA, 9, -9, 9, zs, zs + 20)
    sp = sp - (MF_.cylinder(1, 9, 9, 72).translate([0, 0, zs + H_SPIGA - .6]) - MF_.cylinder(.61, R_SPIGA, R_SPIGA - .6, 72).translate([0, 0, zs + H_SPIGA - .6]))
    return m + rot(sp) - cil((*c, 0), (*c, 300), D_PASSACAVO / 2)

class Chioma:
    DZ = .5; N = 448
    def __init__(s, n):
        s.n = n; P = s.P = PIN[n]; T = S_['pino%d' % P['i']]; hc = P['hc']; N = s.N
        T2 = np.empty(T.shape[:2] + (N, 2)); T2[:, :, ::2] = T; T2[:, :, 1::2] = (T + np.roll(T, -1, 2)) / 2
        s.zb = float(T[6, 2, :, 1].min()); s.z = np.arange(s.zb, hc + 1.5 + 1e-6, s.DZ); K = len(s.z)
        r = np.zeros((K, N))
        for k in range(7):
            for i in range(N):
                p = T2[k, ::-1, i]; r[:, i] = np.maximum(r[:, i], np.interp(s.z, p[:, 1], p[:, 0], left=0, right=0))
        cima = np.interp(s.z, [T[0, 0, 0, 1] - .1, hc + 1.5], [3.8, .5], left=0); r = np.maximum(r, cima[:, None])
        s.r = np.maximum(inviluppo(r, s.DZ), .5)
        s.ri = s.erodi(SP_CHIOMA)
    def erodi(s, t):
        """offset interno di spessore t (erosione con una sfera), poi soffitti entro lo sbalzo massimo"""
        out = np.full_like(s.r, 1e9); nz = int(t / s.DZ); dth = TAU / s.N
        for a in range(-nz, nz + 1):
            h = np.pad(s.r, ((nz, nz), (0, 0)), mode='edge')[nz + a:len(s.r) + nz + a]
            for b in range(-5, 6):
                ds = b * dth * s.r; q = t * t - (a * s.DZ) ** 2 - ds ** 2
                out = np.where(q >= 0, np.minimum(out, np.roll(h, -b, 1) - np.sqrt(np.maximum(q, 0))), out)
        out = inviluppo(out, s.DZ, su=False); return out
    def interp(s, A):
        E = np.column_stack([A, A[:, :1]]); return RegularGridInterpolator((s.z, np.linspace(0, TAU, s.N + 1)), E, bounds_error=False, fill_value=None)
    def solido(s, R_, zmax=None, giu=0.):
        k = np.ones(len(s.z), bool) if zmax is None else s.z <= zmax; z = s.z[k].copy(); R_ = R_[k]
        if giu: z = np.concatenate([[z[0] - giu], z]); R_ = np.vstack([R_[:1], R_])
        return polare(np.maximum(R_, .02), z + s.P['zb'], (s.P['x'], s.P['y']))
def scegli_led(C):
    """posti validi (foro nella parete, LED + reofori piegati dentro) e scelta: piu' davanti che dietro, ben distribuiti"""
    P = C.P; fo = C.interp(C.r); fi = C.interp(C.ri); rami = S_['pino%d_rami' % P['i']]; cand = []
    ang = np.linspace(0, TAU, 12, endpoint=False)
    def dentro(q, m=.05):
        r = np.hypot(q[:, 0], q[:, 1]); return np.all(r < fi(np.column_stack([q[:, 2], np.arctan2(q[:, 1], q[:, 0]) % TAU])) - m)
    for k, th, rr, zz in rami:
        if k < 1: continue
        best = None
        for dz in np.arange(2.5, 13, .5):
            for dt in (0, .06, -.06):
                t = th + dt; z = zz + dz; e = 2.5 / rr
                f = lambda a, b: float(fo((b, a % TAU))); r = f(t, z)
                gz = (f(t, z + 1.5) - f(t, z - 1.5)) / 3; gt = (f(t + e, z) - f(t - e, z)) / (2 * e * r)
                if gz > -.15: continue
                u, v = np.array([math.cos(t), math.sin(t), 0]), np.array([-math.sin(t), math.cos(t), 0])
                nrm = u - gt * v + np.array([0, 0, -gz]); nrm /= np.linalg.norm(nrm); eln = math.asin(nrm[2]); ho = nrm[:2] / np.linalg.norm(nrm[:2]); p = u * r + np.array([0, 0, z])
                for el in np.linspace(.15, eln, 5):
                    d = np.array([ho[0] * math.cos(el), ho[1] * math.cos(el), math.sin(el)]); a = np.cross(d, [0, 0, 1.]); a /= np.linalg.norm(a); b = np.cross(d, a)
                    ring = lambda s_, R_: p - d * s_ + R_ * (np.outer(np.cos(ang), a) + np.outer(np.sin(ang), b))
                    s0 = next((s_ for s_ in np.arange(SP_CHIOMA, SP_CHIOMA + 1.3, .1) if dentro(ring(s_, D_BORDO3 / 2 + .1), 0)), None)
                    if s0 is None: continue
                    if not all(dentro(ring(s0 + q, 2.1)) for q in np.arange(1, SPAZIO_LED + .1, 1)): continue
                    corpo = np.vstack([ring(s0 + SPAZIO_LED, 2.1), ring(-3, 1.6)])
                    if any(abs((p - d * q)[2] - Z_DISCO - SP_DISCO / 2) < SP_DISCO / 2 + 2.6 for q in np.arange(s0, s0 + SPAZIO_LED + .1, .5)): continue      # non incrocia il disco
                    w = p + d * 4 + (P['x'], P['y'], P['zb']); fuori_tetto = max(abs(w[0] - HX) - LFALDA - 3, OY0 - w[1], w[1] - OY1, 0)
                    if fuori_tetto < 6 and w[2] < ZCOLMO - ROOF_K * abs(w[0] - HX) + 16: continue                 # lontano dal tetto della baita
                    if abs(p[1]) < 3 or np.abs(corpo[:, 1]).min() < 1.0 or len(set(np.sign(corpo[:, 1]))) > 1: continue
                    co = s0 * 3 + dz * .35 + el
                    if best is None or co < best[0]: best = (co, k, t % TAU, p, d, s0)
                    break
        if best: cand.append(best)
    print(C.n, 'rami con posto valido', len(cand), 'davanti', sum(c[3][1] < 0 for c in cand))
    sel = []
    for davanti, q in ((True, N_DAVANTI), (False, N_LED - N_DAVANTI)):
        l = [c for c in cand if (c[3][1] < 0) == davanti]; assert len(l) >= q, (C.n, davanti, len(l))
        s = [max(l, key=lambda c: -c[3][2])]
        while len(s) < q: s.append(max((c for c in l if not any(c is o for o in s)), key=lambda c: min(np.linalg.norm(c[3] - o[3]) for o in s)))
        sel += s
    sel.sort(key=lambda c: (c[1], c[2])); return sel
def g_pini():
    from concurrent.futures import ProcessPoolExecutor
    cal = {'pini': {}}; L = carica('led.json', {}); L['colorati'] = []; L['bianchi'] = []
    with ProcessPoolExecutor(3) as ex:
        for c_, l_, v_ in ex.map(un_pino, PIN):
            cal['pini'].update(c_); L['colorati'] += l_['colorati']; L['bianchi'] += l_['bianchi']; VOCI.extend(v_)
    json.dump(cal, open(os.path.join(QUI, '_calcoli.json'), 'w')); json.dump(L, open(os.path.join(QUI, 'led.json'), 'w'), indent=1); cadquery('pini')
def un_pino(nome):
    cal = {'pini': {}}; L = dict(colorati=[], bianchi=[]); VOCI.clear()
    for n, P in ((nome, PIN[nome]),):
        C = Chioma(n); c = np.array((P['x'], P['y'], P['zb'])); sel = scegli_led(C)
        rmin = C.ri.min(1); ztop = C.z[np.where(rmin > 1.6)[0].max()]
        cav = C.solido(C.ri, ztop, giu=1); corpo = C.solido(C.r) - cav
        fori = [cil(c + p + d * 6, c + p - d * (s0 + 1.5), D_LED3 / 2) for _, _, _, p, d, s0 in sel]; corpo = corpo - unione(fori)
        # meta' davanti (y<0) e dietro, con linguette interne sulla meta' davanti
        T = C.z[:, None]; th = np.arange(C.N) * TAU / C.N; Y = C.ri * np.sin(th); X = C.ri * np.cos(th); ling = []
        hc = P['hc']; zl = [hc * f for f in ((.16, .40, .62) if hc < 150 else (.14, .34, .54, .70))]
        prof = np.full(C.ri.shape, -.6)
        for sx in (-1, 1):
            for z1 in zl:
                occ = [abs((p - d * 4)[2] - z1 - 5) for _, _, _, p, d, s0 in sel if (p[0] > 0) == (sx > 0) and abs(p[1]) < 9]
                H = 10; vicino = (np.sign(X) == sx) & (Y > -5) & (Y < 3.5) & (T > z1) & (T < z1 + H + 4)
                sal = np.minimum((T - z1 - np.maximum(Y + .5, 0) * 1.0) * .8, 1.5)                # rampa a 45 gradi: niente sbalzi
                prof = np.where(vicino & (T - z1 < H + np.minimum(0, 0)), np.maximum(prof, np.where(sal > .1, sal, -.6)), prof)
        lim = C.ri - G_INNESTO; q4 = C.N // 4
        for idx in (np.arange(0, q4 // 2), C.N // 2 - np.arange(0, q4 // 2)):        # lato x>0 e lato x<0, y crescente
            cx = np.abs(X[:, idx]); mn = np.minimum.accumulate(cx, 1) - G_INNESTO - .05; lim[:, idx] = np.minimum(lim[:, idx], mn / np.abs(np.cos(th[idx])))
        A_ = C.solido(lim, ztop); B_ = C.solido(np.where(prof > 0, np.minimum(lim, C.ri - G_INNESTO) - prof, C.ri + .6), ztop); lin = A_ - B_
        saldo = (C.solido(C.ri + .4, ztop) - C.solido(C.ri - G_INNESTO - .01, ztop)); maschera = C.solido(C.ri + .8, ztop) - C.solido(np.where(prof > .25, C.ri - 3, C.ri + 1), ztop)
        y = P['y']; davanti = corpo.trim_by_plane([0, -1, 0], -y); dietro = corpo.trim_by_plane([0, 1, 0], y)
        lin = lin + (saldo ^ maschera).trim_by_plane([0, -1, 0], -(y - .4))
        lin = lin - unione([cil(c + p + d * 2, c + p - d * (s0 + SPAZIO_LED), 2.4) for _, _, _, p, d, s0 in sel])
        pz = [q for q in lin.decompose() if q.volume() > 4]; davanti = davanti + unione(pz)
        dd = davanti.decompose(); davanti = max(dd, key=lambda q: q.volume())
        print(n, 'linguette', len(pz), 'pezzi staccati scartati', [round(q.volume(), 1) for q in dd if q.volume() < 500])
        mezzo = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1.]])
        aggiungi(f'pino_{n}_chioma_davanti', 'verde', davanti); aggiungi(f'pino_{n}_chioma_dietro', 'verde', dietro)
        aggiungi(f'pino_{n}_tronco', 'marrone', tronco_pino(n))
        # disco: segue la parete interna, ridotto dove impedirebbe di chiudere le meta' in orizzontale
        k = (C.z >= Z_DISCO - .9) & (C.z <= Z_DISCO + SP_DISCO + .9); rd = C.ri[k].min(0)
        x_, y_ = rd * np.cos(th), rd * np.sin(th); q = []
        for i in range(C.N):
            # estensione in x a |y| minori sullo stesso lato
            same = (np.sign(x_) == np.sign(x_[i])) & (np.sign(y_) == np.sign(y_[i]) if abs(y_[i]) > .01 else True) & (abs(y_) <= abs(y_[i]))
            xm = abs(x_[same]).min() if same.any() else abs(x_[i]); q.append((math.copysign(min(abs(x_[i]), xm), x_[i]), y_[i]))
        cs = CS([np.array(q)]).offset(-.8, m3.JoinType.Round).offset(.4, m3.JoinType.Round); pol = max(cs.to_polygons(), key=len)
        pol = trimesh.path.polygons.Polygon(pol).simplify(.04).exterior.coords[:-1]
        # LED bianchi da 5 mm sull'asta, lontani dalle pareti
        ip = np.column_stack([X.ravel(), Y.ravel(), np.repeat(C.z, C.N)]); kd = cKDTree(ip); bia = []
        zmin = Z_DISCO + 27; zz = np.arange(zmin, hc, .5); prova = lambda q, z: min(kd.query([[q[0], q[1], z + h_] for h_ in (1, 3, 5, 7)])[0]) - 2.5
        zalto = max(z for z in zz if prova((0, 0), z) >= DIST_BIANCHI)
        zlat = max(z for z in zz if prova((7.2, 0), z) >= DIST_BIANCHI and prova((-7.2, 0), z) >= DIST_BIANCHI)
        bia += [(11.6, 0, Z_DISCO + 9), (-7.2, 0, max(zmin, zlat - max(14, (zlat - zmin) / 2))), (7.2, 0, zlat)]
        bia.append((0, 0, zalto)); dist = [round(float(prova(b[:2], b[2])), 1) for b in bia]; print(n, 'bianchi z', [round(b[2]) for b in bia], 'distanza parete', dist)
        cal['pini'][n] = dict(disco=[[round(a, 3), round(b, 3)] for a, b in pol], bianchi=[[P['x'] + b[0], P['y'] + b[1], P['zb'] + b[2]] for b in bia])
        for j, b in enumerate(bia): L['bianchi'].append(dict(pino=n, p=[P['x'] + b[0], P['y'] + b[1], P['zb'] + float(b[2])], distanza=dist[j]))
        for j, (_, k, t, p, d, s0) in enumerate(sel): L['colorati'].append(dict(pino=n, p=(c + p - d * s0).tolist(), d=d.tolist(), colore=COLORI_LED[j % 5], linea='AB'[j % 2], palco=int(k), davanti=bool(p[1] < 0), sporge=round(L_LED3 - s0, 2)))
    return cal['pini'], L, list(VOCI)

# ---------------- BAITA ----------------
def g_baita():
    r, p = 2.62 * BS, 5.6 * BS; dz = .2; zs = np.arange(ZF, ZR0 + 2, dz); hz = zs - ZF; du = .2
    def tronchi(fase):
        f = np.full(len(zs), -9.)
        for k in range(-1, 14):
            c = r + k * p + fase; q = r * r - (hz - c) ** 2; f = np.maximum(f, np.where(q > 0, np.sqrt(np.maximum(q, 0)), -9))
        return np.maximum(f, .5)
    def facciata(lung, fase, elementi, fissi=()):
        us = np.arange(-lung / 2 - 3.6 * BS, lung / 2 + 3.6 * BS + .01, du); U, H = np.meshgrid(us, hz); g = np.repeat(tronchi(fase)[:, None], len(us), 1)
        e = np.minimum(1, (lung / 2 + 3.6 * BS - abs(U)) / .8); g = np.maximum(.45, g - (1 - e) * .7)          # testate smussate
        f = g.copy()
        for u0, u1, h0, h1, w in fissi: f = np.where((U >= u0) & (U <= u1) & (H >= h0) & (H <= h1), w, f)
        return us, U, H, f, g, elementi
    def metti(f, U, H, el):
        for u0, u1, h0, h1, w in el: f = np.where((U >= u0 - 1e-6) & (U <= u1 + 1e-6) & (H >= h0 - 1e-6) & (H <= h1 + 1e-6), np.maximum(f, w), f)
        return f
    def finestra(a, b, c, d, scuri=True):
        el = [(a - 1.2, a, c - 1.2, d + 1.2, 4), (b, b + 1.2, c - 1.2, d + 1.2, 4), (a, b, d, d + 1.2, 4), (a - 1.5, b + 1.5, c - 1.8, c, 4)]
        if scuri:
            w = (b - a) * .42
            for u0, u1 in ((a - 1.4 - w, a - 1.4), (b + 1.4, b + 1.4 + w)):
                el.append((u0, u1, c - .8, d + .8, 3.6))
                for q in (c + 2, d - 2): el.append((u0 + .4, u1 - .4, q - .7, q + .7, 4.5))
        return el
    sc = lambda l: [tuple(v * BS for v in e) for e in l]
    F1, F2, FG, FL, SPI = (-29, -14, 10, 23), (14, 29, 10, 23), (-7, 7, 38, 50), (-8, 8, 10, 23), (-3.5, 3.5, 14, 20.5)
    # facciata davanti
    us, U, H, f, g, _ = facciata(HW * BS, 0, [])
    zt_l = (HWALL + HW / 2 * ROOF_K + 1.2) * BS - ROOF_K * abs(U)                  # linea del tetto
    listello = lambda f: np.where((H > zt_l - 8.0) & (H > HWALL * BS - 6.5) & (abs(U) < LFALDA), 2.4 * BS, f)
    f = listello(f); f = np.where((abs(U) < HB + .4) & (H > 32 * BS - 3.2) & (H < 32 * BS + 2.4), 3.0, f)
    f = np.where((abs(U) < 7.5 * BS) & (H < 24 * BS), .5, f)                       # porta: pannello sottile 0,8 mm
    doghe = []
    for i in range(4):
        u0 = (-6.5 + i * 3.3); u1 = u0 + 2.7
        doghe += [(u0, u1, 0, 14, 2.0), (u0, u1, 20.5, 23, 2.0)] if i in (1, 2) else [(u0, u1, 0, 23, 2.0)]
    el = finestra(*F1) + finestra(*F2) + finestra(*FG, scuri=False) + doghe + [(-9, -6.9, 0, 25, 4), (6.9, 9, 0, 25, 4), (-9.5, 9.5, 23, 25.6, 4)]
    f = inviluppo(metti(f, U, H, sc(el)), dz); g = inviluppo(g, dz)
    dav = rilievo(us, zs, f, g, lambda u, w, z: (HX + u, Y0 - w, z))
    us, U, H, f, g, _ = facciata(HW * BS, 0, []); f = inviluppo(listello(f), dz); g = inviluppo(g, dz); die = rilievo(us, zs, f, g, lambda u, w, z: (HX - u, Y1 + w, z))
    us, U, H, f, g, _ = facciata(HD * BS, p / 2, []); f = inviluppo(metti(f, U, H, sc(finestra(*FL))), dz); g = inviluppo(g, dz)
    sx = rilievo(us, zs, f, g, lambda u, w, z: (X0 - w, HY - u, z)); dx = rilievo(us, zs, f, g, lambda u, w, z: (X1 + w, HY + u, z))
    m = unione([dav, die, sx, dx]); m = m - box(X0 + F_DENTRO, X1 - F_DENTRO, Y0 + F_DENTRO, Y1 - F_DENTRO, ZF - 5, 300)
    fil = lambda g_: prisma([(HX, ZR0 - g_), (HX - 80, ZR0 - g_ - 80 * ROOF_K), (HX - 80, ZF - 90), (HX + 80, ZF - 90), (HX + 80, ZR0 - g_ - 80 * ROOF_K)], -300, 300).transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float))
    m = m ^ fil(.15)
    Z = lambda v: ZF + v * BS; fin = []; aperture = [('davanti_sx', 'f', F1), ('davanti_dx', 'f', F2), ('alta', 'f', FG), ('porta', 'f', SPI), ('lato_sx', 's', FL), ('lato_dx', 'd', FL)]
    for nome, lato, (a, b, c, d) in aperture:
        u0, u1, h0, h1 = a * BS, b * BS, Z(c), Z(d); s = SP_FINESTRA; bo = 1.8
        mp = {'f': lambda q: q.transform(np.array([[1, 0, 0, HX], [0, -1, 0, Y0], [0, 0, 1, 0]], float)), 's': lambda q: q.transform(np.array([[0, -1, 0, X0], [-1, 0, 0, HY], [0, 0, 1, 0]], float)),
              'd': lambda q: q.transform(np.array([[0, 1, 0, X1], [1, 0, 0, HY], [0, 0, 1, 0]], float))}[lato]        # locale: (u, w fuori, z)
        m = m - mp(box(u0, u1, -9, 9, h0, h1)); mu, mz = (u0 + u1) / 2, (h0 + h1) / 2
        lastra = box(u0 - bo, u1 + bo, -F_DENTRO - .05 - s, -F_DENTRO - .05, h0 - (bo if nome != 'porta' else 1.5), h1 + bo)
        if nome != 'porta':
            m = m + mp(box(mu - .6, mu + .6, -F_DENTRO, 2.0, h0 - .3, h1 + .3)) + mp(box(u0 - .3, u1 + .3, -F_DENTRO, 2.0, mz - .6, mz + .6))
            for q0, q1 in ((u0 + .25, mu - .85), (mu + .85, u1 - .25)):          # neve del davanzale: entra da dentro insieme alla finestra
                b_ = box(q0, q1, -F_DENTRO - .5, 5.0, h0 + .1, h0 + 1.5); lastra = lastra + (b_ - cil((q0 - 1, 5.0, h0 + 1.5), (q1 + 1, 5.0, h0 + 1.5), .5))
        fin.append((nome, lato, mp(lastra)))
    for u in (-20, 14): m = m - box(HX + u - G_INNESTO, HX + u + 6 + G_INNESTO, Y0 - 9, Y0 + 5, ZB2 + .1 * BS - .15, ZB2 + 1.7 * BS + .15)
    m = max(m.decompose(), key=lambda q: q.volume()); aggiungi('baita_pareti', 'marrone', m, semplifica=.015)
    A = {'f': [[1, 0, 0], [0, 0, 1], [0, -1, 0]], 's': [[0, 1, 0], [0, 0, 1], [-1, 0, 0]], 'd': [[0, 1, 0], [0, 0, 1], [1, 0, 0]]}
    A['s'] = [[0, -1, 0], [0, 0, 1], [-1, 0, 0]]
    for nome, lato, q in fin:
        rot = np.array(A[lato], float); assert abs(np.linalg.det(rot) - 1) < 1e-9, (nome, np.linalg.det(rot)); aggiungi('finestra_' + nome, 'bianco', q, rot=rot, semplifica=0)
    # neve sul tetto
    top = lambda x, g_: ZR0 + SP_TETTO / COSK + g_ - ROOF_K * abs(x - HX); a = math.atan(ROOF_K)
    zcyl = ZCOLMO + 4.4 * BS; cy = cil((HX, OY0 + 1.5 * BS, zcyl), (HX, OY1 - 1.5 * BS, zcyl), 3.1 * BS)
    for sg, k, nome in ((-1, 0, 'sx'), (1, 1, 'dx')):
        G = S_['neve_tetto_%d' % k].reshape(91, 61, 3); B_ = G.copy(); B_[..., 2] -= 14; n = 91 * 61
        I = np.arange(n).reshape(91, 61); a_, b_, c_, d_ = I[:-1, :-1].ravel(), I[:-1, 1:].ravel(), I[1:, 1:].ravel(), I[1:, :-1].ravel()
        F = [np.column_stack([a_, b_, c_]), np.column_stack([a_, c_, d_]), n + np.column_stack([a_, c_, b_]), n + np.column_stack([a_, d_, c_])]; bo = np.concatenate([I[0, :-1], I[:-1, -1], I[-1, :0:-1], I[:0:-1, 0]]); nx = np.roll(bo, -1)
        F += [np.column_stack([bo, n + bo, n + nx]), np.column_stack([bo, n + nx, nx])]
        q = man(np.vstack([G.reshape(-1, 3), B_.reshape(-1, 3)]), np.vstack(F)) + cy
        nrm = np.array([sg * ROOF_K * COSK, 0, COSK]); q = q.trim_by_plane(nrm.tolist(), float(nrm @ [HX, 0, ZR0 + (SP_TETTO) / COSK + .12])).trim_by_plane([sg, 0, 0], sg * HX + .1)
        if sg > 0: ms = 5 * BS + .3; q = q - box(CX - ms, CX + ms, CY - ms, CY + ms, 0, 300)
        q = max(q.decompose(), key=lambda w: w.volume()); t = -sg * a          # ruota la falda in piano
        aggiungi('neve_tetto_' + nome, 'bianco', q, rot=np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]))
    i = NOMI.index('neve_comignolo'); aggiungi('neve_comignolo', 'bianco', sasso_m(i).trim_by_plane([0, 0, 1], ZC + 23 * BS + .02), semplifica=0)
    gh = unione([sasso_m(i) for i, n in enumerate(NOMI) if n == 'ghirlanda']); b = gh.bounding_box(); yt = b[1] + (b[4] - b[1]) * .72
    aggiungi('ghirlanda', 'verde', gh.trim_by_plane([0, -1, 0], -yt).translate([0, Y0 - 2.0 * BS - .08 - yt, 0]), rot=np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float), semplifica=0)
    cadquery('baita'); L = carica('led.json', {}); L['camino'] = [dict(p=[x, y, ZF - 1.5], colore=c) for x, y, c in LED_CAMINO]; json.dump(L, open(os.path.join(QUI, 'led.json'), 'w'), indent=1)

if __name__ == '__main__':
    G = {'tronco': g_tronco, 'prato': g_prato, 'pini': g_pini, 'baita': g_baita, 'provini': lambda: cadquery('provini')}
    for g in ([a for a in sys.argv[1:] if a[0] != '-'] or list(G)):
        print('=====', g); VOCI.clear(); G[g](); registra(VOCI) if VOCI else None
