"""gar_py.py - Leitura, extração e reempacotamento de arquivos .gar (Farming Simulator 15-25).

Python puro (sem bibliotecas), roda no Chaquopy. O .gar original nunca é alterado.

    import gar_py as gar            # ou: from fs20_engine import gar_py as gar

    print(gar.info("/caminho/dataS.gar"))
    gar.list_files("/caminho/dataS.gar", "main")                  # [(caminho, tamanho), ...]
    gar.extract_selected("/caminho/dataS.gar", "/saida", ["scripts/main.lua", "gui"])
    gar.extract_all("/caminho/dataS.gar", "/saida")               # lento no celular (ver nota)
    print(gar.repack("/caminho/dataS.gar", "/saida", "/caminho/dataS_novo.gar",
                     only=["scripts/main.lua"]))

NOTA DE VELOCIDADE: a cifra é feita bloco a bloco em Python. Abrir (decifrar a tabela),
listar, pesquisar, extrair alguns arquivos e reempacotar poucos arquivos são rápidos.
Extrair TUDO ou comparar TODOS os arquivos (repack sem 'only') é bem mais lento que em Java.
Por isso repack/changed_files aceitam only=[caminhos] com os arquivos que você sabe que mudaram.
"""
import os
import struct

_M = 0xFFFFFFFF

# ---------------------------------------------------------------- tabelas
_RAW = [
    [14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7, 0, 15, 7, 4, 14, 2, 13, 1, 10, 6, 12, 11, 9, 5, 3, 8, 4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9, 7, 3, 10, 5, 0, 15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13],
    [15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10, 3, 13, 4, 7, 15, 2, 8, 14, 12, 0, 1, 10, 6, 9, 11, 5, 0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12, 6, 9, 3, 2, 15, 13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9],
    [10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8, 13, 7, 0, 9, 3, 4, 6, 10, 2, 8, 5, 14, 12, 11, 15, 1, 13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2, 12, 5, 10, 14, 7, 1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12],
    [7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15, 13, 8, 11, 5, 6, 15, 0, 3, 4, 7, 2, 12, 1, 10, 14, 9, 10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3, 14, 5, 2, 8, 4, 3, 15, 0, 6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14],
    [2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9, 14, 11, 2, 12, 4, 7, 13, 1, 5, 0, 15, 10, 3, 9, 8, 6, 4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12, 5, 6, 3, 0, 14, 11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3],
    [12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11, 10, 15, 4, 2, 7, 12, 9, 5, 6, 1, 13, 14, 0, 11, 3, 8, 9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10, 1, 13, 11, 6, 4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13],
    [4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1, 13, 0, 11, 7, 4, 9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6, 1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0, 5, 9, 2, 6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12],
    [13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7, 1, 15, 13, 8, 10, 3, 7, 4, 12, 5, 6, 11, 0, 14, 9, 2, 7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13, 15, 3, 5, 8, 2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11]
]
_PBOX = [23, 15, 9, 1, 19, 4, 5, 14, 8, 16, 2, 20, 6, 12, 22, 31,
         24, 18, 7, 29, 28, 3, 21, 13, 0, 26, 10, 25, 27, 30, 17, 11]
_ORDER = [1, 0, 2, 3, 4, 5, 7, 6]
_PC1 = [57, 49, 41, 33, 25, 17, 9, 1, 58, 50, 42, 34, 26, 18, 10, 2, 59, 51, 43, 35, 27, 19, 11, 3, 60, 52, 44, 36,
        63, 55, 47, 39, 31, 23, 15, 7, 62, 54, 46, 38, 30, 22, 14, 6, 61, 53, 45, 37, 29, 21, 13, 5, 28, 20, 12, 4]
_PC2 = [14, 17, 11, 24, 1, 5, 3, 28, 15, 6, 21, 10, 23, 19, 12, 4, 26, 8, 16, 7, 27, 20, 13, 2,
        41, 52, 31, 37, 47, 55, 30, 40, 51, 45, 33, 48, 44, 49, 39, 56, 34, 53, 46, 42, 50, 36, 29, 32]
_ROTS = [1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1]

_KEYS = [("FS15-25", (0x30D0D6B6, 0x14B281C4, 0x2F28AC14, 0x29F53CB9)),
         ("FS13_B (.dlc)", (0x23F0EA64, 0x317FAC94, 0x1B0C37E7, 0x2501A594)),
         ("FS13_A", (0x27D85CB2, 0x12E5C984, 0x27D85CB3, 0x12E5C985))]


def _build_tables():
    sp = []
    for slot in range(8):
        sb = _RAW[_ORDER[slot]]
        t = []
        for i in range(64):
            row = ((i >> 5) << 1) | (i & 1)
            col = (i >> 1) & 0xF
            val = sb[row * 16 + col]
            out = 0
            for b in range(4):
                if val & (1 << (3 - b)):
                    out |= 1 << _PBOX[slot * 4 + b]
            t.append(out)
        sp.append(t)
    sb7 = []
    for i in range(86):
        v = 0
        if i & 1: v |= 1
        if i & 4: v |= 1 << 8
        if i & 16: v |= 1 << 16
        if i & 64: v |= 1 << 24
        sb7.append(v)
    sb8 = []
    for i in range(16):
        v = 0
        if i & 1: v |= 1 << 24
        if i & 2: v |= 1 << 16
        if i & 4: v |= 1 << 8
        if i & 8: v |= 1
        sb8.append(v)
    return sp, sb7, sb8


_SP, _SB7, _SB8 = _build_tables()


def _ip_ref(blk):
    e = _SB7[blk[7] & 0x55]
    for i in range(6, -1, -1):
        e = ((e << 1) | _SB7[blk[i] & 0x55]) & _M
    o = _SB7[(blk[7] >> 1) & 0x55]
    for i in range(6, -1, -1):
        o = ((o << 1) | _SB7[(blk[i] >> 1) & 0x55]) & _M
    return e, o


def _fp_ref(l, r):
    ecx = eax = 0
    for sh in (24, 16, 8, 0):
        ecx = ((ecx << 1) | _SB8[(l >> sh) & 0xF]) & _M
        ecx = ((ecx << 1) | _SB8[(r >> sh) & 0xF]) & _M
    for sh in (28, 20, 12, 4):
        eax = ((eax << 1) | _SB8[(l >> sh) & 0xF]) & _M
        eax = ((eax << 1) | _SB8[(r >> sh) & 0xF]) & _M
    return bytes([ecx >> 24 & 255, ecx >> 16 & 255, ecx >> 8 & 255, ecx & 255,
                  eax >> 24 & 255, eax >> 16 & 255, eax >> 8 & 255, eax & 255])


def _byte_tables(bit_map):
    """bit_map[i] = posição de saída do bit de entrada i (0..63). Devolve 8 tabelas de 256 valores."""
    tabs = []
    for j in range(8):
        t = [0] * 256
        for v in range(256):
            out = 0
            for bi in range(8):
                if v & (1 << bi):
                    out |= 1 << bit_map[j * 8 + bi]
            t[v] = out
        tabs.append(t)
    return tabs


def _build_perm_tables():
    # IP: bit (byte*8+bit) do bloco -> bit do word W = (odd << 32) | even
    ip_map = [0] * 64
    for pos in range(64):
        blk = bytearray(8)
        blk[pos // 8] = 1 << (pos % 8)
        e, o = _ip_ref(blk)
        w = (o << 32) | e
        ip_map[pos] = w.bit_length() - 1
    # FP: bit idx de X = (r << 32) | l -> bit da saída (little-endian de 64 bits)
    fp_map = [0] * 64
    for idx in range(64):
        x = 1 << idx
        out = int.from_bytes(_fp_ref(x & _M, x >> 32), "little")
        fp_map[idx] = out.bit_length() - 1
    ip_inv = [0] * 64
    fp_inv = [0] * 64
    for i, p in enumerate(ip_map): ip_inv[p] = i
    for i, p in enumerate(fp_map): fp_inv[p] = i
    return (_byte_tables(ip_map),    # bloco -> W            (decifrar, entrada)
            _byte_tables(fp_map),    # X -> bloco            (decifrar, saída)
            _byte_tables(fp_inv),    # bloco claro -> X      (cifrar, entrada)
            _byte_tables(ip_inv))    # W -> bloco cifrado    (cifrar, saída)


_IPT, _FPT, _FPI, _IPI = _build_perm_tables()


# ---------------------------------------------------------------- cifra
class GarCipher:
    def __init__(self, k1, k2, k3, k4):
        q = [k3, k4, k1, k2]
        ks = [(q[i] >> (8 * j)) & 0xFF for i in range(4) for j in range(4)]
        s = list(range(256))
        j = 0
        for i in range(256):
            j = (j + s[i] + ks[i % 16]) & 0xFF
            s[i], s[j] = s[j], s[i]
        self._rc4 = s
        key64 = [(w >> (8 * b)) & 0xFF for w in (k1, k2) for b in range(4)]
        cd = 0
        for pos in _PC1:
            cd = (cd << 1) | ((key64[(pos - 1) // 8] >> (7 - ((pos - 1) % 8))) & 1)
        c = (cd >> 28) & 0x0FFFFFFF
        d = cd & 0x0FFFFFFF
        subkeys = []
        for rnd in range(16):
            r = _ROTS[rnd]
            c = ((c << r) | (c >> (28 - r))) & 0x0FFFFFFF
            d = ((d << r) | (d >> (28 - r))) & 0x0FFFFFFF
            comb = (c << 28) | d
            six = [0] * 8
            for i in range(48):
                six[i // 6] = (six[i // 6] << 1) | ((comb >> (56 - _PC2[i])) & 1)
            subkeys.append(((six[0] << 24) | (six[1] << 16) | (six[2] << 8) | six[3],
                            (six[4] << 24) | (six[5] << 16) | (six[6] << 8) | six[7]))
        rk = [(ka >> 12, ka >> 8, ka >> 4, ka, kb >> 13, kb >> 9, kb >> 5, kb) for ka, kb in subkeys]
        # decifrar: n rodadas usam os pares n-1 .. 0 ; cifrar: 0 .. n-1
        self._dec_rounds = [[rk[n - 1 - i] for i in range(n)] for n in range(17)]
        self._enc_rounds = [[rk[i] for i in range(n)] for n in range(17)]
        self._sched = []
        for cp in range(34):
            if cp <= 31:
                self._sched.append(((cp + 2) // 2, (cp + 1) % 2 == 0))
            else:
                self._sched.append((0, cp == 33))
        self._ks = []                   # (xor_a, xor_b) por uso do RC4
        self._ks_state = list(s)

    def _more_ks(self, count):
        st = self._ks_state
        out = self._ks
        while len(out) < count:
            res = [0] * 8
            j = 0
            for i in range(1, 5):
                j = (j + st[i]) & 0xFF
                st[i], st[j] = st[j], st[i]
                res[i - 1] = st[(st[i] + st[j]) & 0xFF]
            j = st[1]
            for i in range(1, 5):
                if i > 1:
                    j = (j + st[i]) & 0xFF
                st[i], st[j] = st[j], st[i]
                res[i + 3] = st[(st[i] + st[j]) & 0xFF]
            d1 = res[0] | (res[1] << 8) | (res[2] << 16) | (res[3] << 24)
            d2 = res[4] | (res[5] << 8) | (res[6] << 16) | (res[7] << 24)
            out.append((d2, d1))        # a ^= d2 ; b ^= d1

    def decrypt(self, data):
        n_bytes = len(data)
        if n_bytes % 8:
            raise ValueError("tamanho não é múltiplo de 8")
        nb = n_bytes // 8
        if nb <= 1:
            return bytes(n_bytes)
        self._more_ks(((nb // 34) + 1) * 17 + 1)
        out = bytearray(n_bytes)
        sp0, sp1, sp2, sp3, sp4, sp5, sp6, sp7 = _SP
        i0, i1, i2, i3, i4, i5, i6, i7 = _IPT
        f0, f1, f2, f3, f4, f5, f6, f7 = _FPT
        sched, drounds, ks = self._sched, self._dec_rounds, self._ks
        pack = struct.pack_into
        use = 0
        o = 0
        for p in range(nb):
            n, rc = sched[p % 34]
            w = (i0[data[o]] | i1[data[o + 1]] | i2[data[o + 2]] | i3[data[o + 3]] |
                 i4[data[o + 4]] | i5[data[o + 5]] | i6[data[o + 6]] | i7[data[o + 7]])
            a = w & _M
            b = w >> 32
            for (k12, k8, k4, k0, j13, j9, j5, j0) in drounds[n]:
                rr = ((b >> 15) | (b << 17)) & _M
                f = (sp0[((k12 ^ rr) >> 12) & 63] | sp1[((k8 ^ rr) >> 8) & 63] |
                     sp2[((k4 ^ rr) >> 4) & 63] | sp3[(k0 ^ rr) & 63] |
                     sp4[((j13 ^ b) >> 11) & 63] | sp5[((j9 ^ b) >> 7) & 63] |
                     sp6[((j5 ^ b) >> 3) & 63] | sp7[((rr >> 16) ^ j0) & 63])
                a, b = b, a ^ f
            if rc:
                xa, xb = ks[use]
                use += 1
                a ^= xa
                b ^= xb
            x = (b << 32) | a
            pack("<Q", out, o, (f0[x & 255] | f1[(x >> 8) & 255] | f2[(x >> 16) & 255] | f3[(x >> 24) & 255] |
                                f4[(x >> 32) & 255] | f5[(x >> 40) & 255] | f6[(x >> 48) & 255] | f7[x >> 56]))
            o += 8
        return bytes(out)

    def encrypt(self, data):
        """Inverso exato de decrypt(). Mínimo de 16 bytes."""
        n_bytes = len(data)
        if n_bytes % 8:
            raise ValueError("tamanho não é múltiplo de 8")
        nb = n_bytes // 8
        if nb < 2:
            raise ValueError("mínimo de 16 bytes para cifrar")
        self._more_ks(((nb // 34) + 1) * 17 + 1)
        out = bytearray(n_bytes)
        sp0, sp1, sp2, sp3, sp4, sp5, sp6, sp7 = _SP
        i0, i1, i2, i3, i4, i5, i6, i7 = _FPI
        o0, o1, o2, o3, o4, o5, o6, o7 = _IPI
        sched, erounds, ks = self._sched, self._enc_rounds, self._ks
        pack = struct.pack_into
        use = 0
        o = 0
        for p in range(nb):
            n, rc = sched[p % 34]
            x = (i0[data[o]] | i1[data[o + 1]] | i2[data[o + 2]] | i3[data[o + 3]] |
                 i4[data[o + 4]] | i5[data[o + 5]] | i6[data[o + 6]] | i7[data[o + 7]])
            a = x & _M
            b = x >> 32
            if rc:
                xa, xb = ks[use]
                use += 1
                a ^= xa
                b ^= xb
            for (k12, k8, k4, k0, j13, j9, j5, j0) in erounds[n]:
                rr = ((a >> 15) | (a << 17)) & _M
                f = (sp0[((k12 ^ rr) >> 12) & 63] | sp1[((k8 ^ rr) >> 8) & 63] |
                     sp2[((k4 ^ rr) >> 4) & 63] | sp3[(k0 ^ rr) & 63] |
                     sp4[((j13 ^ a) >> 11) & 63] | sp5[((j9 ^ a) >> 7) & 63] |
                     sp6[((j5 ^ a) >> 3) & 63] | sp7[((rr >> 16) ^ j0) & 63])
                a, b = b ^ f, a
            w = (b << 32) | a
            pack("<Q", out, o, (o0[w & 255] | o1[(w >> 8) & 255] | o2[(w >> 16) & 255] | o3[(w >> 24) & 255] |
                                o4[(w >> 32) & 255] | o5[(w >> 40) & 255] | o6[(w >> 48) & 255] | o7[w >> 56]))
            o += 8
        return bytes(out)


# ---------------------------------------------------------------- arquivo GAR
class Entry:
    __slots__ = ("index", "name", "flags", "xsize", "size", "offset")

    def __init__(self, index, name, flags, xsize, size, offset):
        self.index, self.name, self.flags = index, name, flags
        self.xsize, self.size, self.offset = xsize, size, offset


def _safe_join(root, name):
    p = os.path.realpath(os.path.join(root, name))
    r = os.path.realpath(root)
    if p != r and not p.startswith(r + os.sep):
        raise IOError("Nome de arquivo inválido dentro do GAR: " + name)
    return p


def _write_file(path, data):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


class Archive:
    def __init__(self, data):
        data = bytes(data)
        if len(data) < 0x200 or data[0x60:0x64] != b"GAR ":
            raise IOError("Não é um arquivo GAR (assinatura 'GAR ' ausente em 0x60).")
        self.data = data
        self.version = struct.unpack_from("<H", data, 0x64)[0]
        count = struct.unpack_from("<I", data, 0x68)[0]
        if self.version >= 3:
            count += struct.unpack_from("<I", data, 0x6C)[0]
        if 0x200 + count * 0x200 > len(data):
            raise IOError("Tabela de arquivos maior que o arquivo.")
        self.cipher = None
        for name, k in _KEYS:
            c = GarCipher(*k)
            if struct.unpack_from("<I", c.decrypt(data[0x200:0x400]), 4)[0] == 0:
                self.cipher, self.key_set = c, name
                break
        if self.cipher is None:
            raise IOError("Não achei a chave de decifragem deste arquivo.")
        self.table = self.cipher.decrypt(data[0x200:0x200 + count * 0x200])
        self.entries = []
        for i in range(count):
            e = self.table[i * 0x200:(i + 1) * 0x200]
            flags, xsize, size, off = struct.unpack_from("<QQQQ", e, 0)
            nm = e[0x28:].split(b"\0", 1)[0].decode("utf-8", "replace").replace("\\", "/")
            self.entries.append(Entry(i, nm, flags, xsize, size, off))

    def info(self):
        return "GAR versão %d · %d arquivos · chave %s · %d bytes" % (
            self.version, len(self.entries), self.key_set, len(self.data))

    def files(self):
        return sorted((e for e in self.entries if e.flags and e.name), key=lambda e: e.name.lower())

    def search(self, query=""):
        q = (query or "").strip().lower()
        return [e for e in self.files() if not q or q in e.name.lower()]

    def read(self, e):
        if e.xsize <= 8:
            return b""
        if e.offset + e.xsize > len(self.data):
            raise IOError("Arquivo fora dos limites: " + e.name)
        return self.cipher.decrypt(self.data[e.offset:e.offset + e.xsize])[:e.size]

    def select(self, items):
        pick = []
        sels = []
        for raw in items:
            s = raw.replace("\\", "/").lstrip("/")
            if s:
                sels.append((s, s if s.endswith("/") else s + "/"))
        for e in self.files():
            if any(e.name == s or e.name.startswith(d) for s, d in sels):
                pick.append(e)
        return pick

    def _extract(self, entries, out_dir, callback):
        done = 0
        for e in entries:
            _write_file(_safe_join(out_dir, e.name), self.read(e))
            done += 1
            if callback:
                callback(done, len(entries), e.name)
        return done

    def extract_all(self, out_dir, callback=None):
        return self._extract(self.files(), out_dir, callback)

    def extract_selected(self, out_dir, items, callback=None):
        return self._extract(self.select(items), out_dir, callback)

    def repack(self, replacements):
        """replacements: {caminho no GAR: bytes novos}. Devolve (bytes do novo .gar, relatório)."""
        changed = []
        for e in self.entries:
            if not e.flags or not e.name:
                continue
            new = replacements.get(e.name)
            if new is not None and new != self.read(e):
                changed.append((e, new))
        if not changed:
            raise IOError("Nenhum arquivo foi alterado em relação ao original.")
        out = bytearray(self.data)
        tbl = bytearray(self.table)
        rep = []
        grown = 0
        for e, new in changed:
            size = len(new)
            pad = 8 - size % 8                       # 1..8: (pad-1) zeros + byte com o valor de pad
            xsize = size + pad
            if xsize < 16:
                raise IOError(e.name + ": arquivos com menos de 8 bytes não são suportados.")
            blob = self.cipher.encrypt(new + bytes(pad - 1) + bytes([pad]))
            offset = e.offset
            if xsize <= e.xsize:
                out[e.offset:e.offset + e.xsize] = blob + bytes(e.xsize - xsize)
                onde = "no mesmo lugar"
            else:
                offset = (len(out) + 15) & ~15
                out.extend(bytes(offset - len(out)))
                out.extend(blob)
                onde = "NO FIM do arquivo (cresceu)"
                grown += 1
            struct.pack_into("<QQQ", tbl, e.index * 0x200 + 8, xsize, size, offset)
            rep.append("alterado: %s (%d bytes) -> %s" % (e.name, size, onde))
        out[0x200:0x200 + len(tbl)] = self.cipher.encrypt(bytes(tbl))
        check = Archive(bytes(out))
        for e in check.entries:
            new = replacements.get(e.name)
            if e.flags and new is not None and check.read(e) != new:
                raise IOError("Verificação falhou em %s. Nada foi gravado." % e.name)
        rep.append("verificação OK")
        if grown:
            rep.append("Aviso: %d arquivo(s) cresceram e foram para o fim do GAR (não testado no jogo)." % grown)
        return bytes(out), "\n".join(rep)


# ---------------------------------------------------------------- funções de conveniência
def open_gar(path):
    with open(path, "rb") as f:
        return Archive(f.read())


def info(gar_path):
    return open_gar(gar_path).info()


def list_files(gar_path, query=""):
    return [(e.name, e.size) for e in open_gar(gar_path).search(query)]


def extract_all(gar_path, out_dir, callback=None):
    return open_gar(gar_path).extract_all(out_dir, callback)


def extract_selected(gar_path, out_dir, items, callback=None):
    return open_gar(gar_path).extract_selected(out_dir, items, callback)


def _read_folder(ar, folder, only):
    names = None if only is None else set(n.replace("\\", "/").lstrip("/") for n in only)
    repl = {}
    for e in ar.entries:
        if not e.flags or not e.name or (names is not None and e.name not in names):
            continue
        p = _safe_join(folder, e.name)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                repl[e.name] = f.read()
    return repl


def changed_files(gar_path, folder, only=None):
    ar = open_gar(gar_path)
    repl = _read_folder(ar, folder, only)
    return sorted(n for n, d in repl.items()
                  if any(e.name == n and e.flags and ar.read(e) != d for e in ar.entries))


def repack(original_gar, folder, out_gar, only=None):
    """Cria out_gar = original_gar + alterações da pasta. only=[caminhos] limita a comparação."""
    if os.path.realpath(original_gar) == os.path.realpath(out_gar):
        raise IOError("A saída precisa ser diferente do original.")
    ar = open_gar(original_gar)
    data, report = ar.repack(_read_folder(ar, folder, only))
    _write_file(out_gar, data)
    return report + "\ngerado: " + os.path.abspath(out_gar)
