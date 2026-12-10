# Auto-match PVS (défaut) contre MTD-f (PTIT_MTDF=1) sur le même binaire.
# Usage : python3 match.py <binaire> <nb_paires> <temps_s> <incrément_s> <workers>
# Ex.   : python3 match.py target/release/ptit-biscuit 60 4 0.04 2   (nécessite pip install chess)
import chess, random, sys, os, subprocess, time, math
from concurrent.futures import ProcessPoolExecutor
BIN, NPAIRS, TC, INC, WORKERS = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])

class Eng:
    def __init__(self, mtdf):
        env = dict(os.environ)
        if mtdf: env["PTIT_MTDF"] = "1"
        else: env.pop("PTIT_MTDF", None)
        self.p = subprocess.Popen([BIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, bufsize=1, env=env)
        self.send("uci"); self.wait("uciok")
    def send(self, s): self.p.stdin.write(s + "\n"); self.p.stdin.flush()
    def wait(self, tok):
        while True:
            l = self.p.stdout.readline()
            if not l: raise RuntimeError("moteur mort")
            if l.startswith(tok): return l
    def go(self, start_fen, moves, wt, bt):
        self.send(f"position fen {start_fen}" + (" moves " + " ".join(moves) if moves else ""))
        self.send(f"go wtime {int(wt*1000)} btime {int(bt*1000)} winc {int(INC*1000)} binc {int(INC*1000)}")
        return self.wait("bestmove").split()[1]
    def close(self):
        try: self.send("quit"); self.p.wait(timeout=2)
        except Exception: pass
        self.p.kill()

def opening(seed):
    rnd = random.Random(seed); b = chess.Board()
    for _ in range(6): b.push(rnd.choice(list(b.legal_moves)))
    return b.fen()

def game(args):
    fen, a_white = args
    A, B = Eng(False), Eng(True)
    b = chess.Board(fen); moves = []; clock = {True: TC, False: TC}
    try:
        while not b.is_game_over(claim_draw=True) and b.ply() < 300:
            eng = A if b.turn == a_white else B
            t0 = time.time()
            mv = eng.go(fen, moves, clock[True], clock[False])
            clock[b.turn] += INC - (time.time() - t0)
            if clock[b.turn] < 0: res, why = ("0-1" if b.turn else "1-0"), "temps"; break
            m = chess.Move.from_uci(mv)
            if m not in b.legal_moves: res, why = ("0-1" if b.turn else "1-0"), f"illegal {mv}"; break
            b.push(m); moves.append(mv)
        else:
            res = b.result(claim_draw=True); why = "fin"
            if res == "*": res = "1/2-1/2"; why = "300 plies"
    finally:
        A.close(); B.close()
    s = 0.5 if res == "1/2-1/2" else (1.0 if (res == "1-0") == a_white else 0.0)
    return s, why

if __name__ == "__main__":
    jobs = [(opening(1000 + i), aw) for i in range(NPAIRS) for aw in (True, False)]
    t0 = time.time(); w = d = l = 0; why = {}
    with ProcessPoolExecutor(WORKERS) as ex:
        for k, (s, r) in enumerate(ex.map(game, jobs), 1):
            w += s == 1; d += s == 0.5; l += s == 0; why[r] = why.get(r, 0) + 1
            if k % 10 == 0: print(f"{k} parties  +{w} ={d} -{l}  {time.time()-t0:.0f}s", flush=True)
    n = w + d + l; p = (w + d/2) / n
    elo = -400*math.log10(1/p - 1) if 0 < p < 1 else float('inf')
    se = math.sqrt(max(p*(1-p) - d/n/4, 1e-9) / n); lo, hi = p - 1.96*se, p + 1.96*se
    f = lambda x: -400*math.log10(1/x - 1) if 0 < x < 1 else float('nan')
    print(f"PVS vs MTD-f : +{w} ={d} -{l} ({n} parties) score {p*100:.1f}%  {elo:+.0f} Elo  [IC95 {f(lo):+.0f}, {f(hi):+.0f}]  fins {why}")
