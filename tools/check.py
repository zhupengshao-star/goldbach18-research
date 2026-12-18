"""Reproduce the published checks. Run from any directory with python -B tools/check.py."""
import argparse
from hashlib import sha256
from pathlib import Path
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from machines import MODELS, ROOT, model, test


def integrity():
    lines = (ROOT / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    checked = set()
    for row in lines:
        expected, name = row.split("  ", 1)
        path = (ROOT / name).resolve()
        assert ROOT in path.parents and path not in checked
        assert sha256(path.read_bytes()).hexdigest() == expected, name
        checked.add(path)
    assert checked
    print("Checksums OK", len(checked), flush=True)


def compile_c(cc, source, dest, no_headers):
    opts = ["-DNO_HEADERS", "-fno-builtin"] if no_headers else []
    subprocess.run([cc, "-O3", "-std=c99", *opts, str(source), "-o", str(dest)], check=True)


def validate_windows(folder):
    """Independently tie the four input snapshots to all20, and verify deletion times."""
    fixed = [int(v) for v in (folder/"local.cfg").read_text().splitlines()[1].split()]
    assert len(fixed) == 36 and fixed[4] == -1
    assert sum((v >= 0) << j for j,v in enumerate(fixed)) == 0x82ffbfeeb
    assert fixed[20] == fixed[35] == 71
    assert all(v == model("fast544")[j] for j,v in enumerate(fixed)
               if v != -2 and j not in (20,35))

    def read(case):
        lines = (folder/(case+".cfg")).read_text().splitlines()
        assert list(map(int,lines[1].split())) == fixed
        for line in lines[2:2+int(lines[0].split()[1])]:
            s,h,limit,g,y,n,*data = map(int,line.split())
            assert len(data) == n+1+data[n]
            yield (s,h,set(data[:n])),limit,(g,y,set(data[n+1:]))

    def advance(tab, cfg):
        s,h,ones = cfg
        ones = ones.copy()
        op = tab[2*s+(h in ones)]
        assert op >= 0
        (ones.add if op&1 else ones.discard)(h)
        return op>>2,h+(1 if op&2 else -1),ones

    local = list(read("local"))
    assert [lim for _,lim,_ in local] == [9,9,10,15]
    ref = model("all20")
    for i,(p,q,k) in enumerate([(4,2,7),(4,2,43),(3,3,55),(2,4,35)]):
        cfg = 14,0,set(range(p+q+3))-{p+1}
        for _ in range(k):
            cfg = advance(ref, cfg)
        assert cfg == local[i][0]
    direct = list(read("direct"))
    assert direct[:2] == local[:2]
    for j,gap in [(2,8),(3,3)]:
        assert direct[j] == (local[j][0],24,(14,1,set(range(1,12 if j==2 else 10))-{gap}))
    expected = [[5,4,9],[3,6,9],[5,5,9],[5,5,6]]
    for omit in range(4):
        case = "omit"+str(omit)
        data = list(read(case))
        rows = [i for i in range(4) if i != omit]
        tab = list(map(int,(folder/(case+".cfg")).read_text().splitlines()[-1].split()))
        assert len(tab) == 36 and tab[34]&2
        for j,(src,lim,goal) in enumerate(data):
            i = rows[j]
            assert (src,lim,goal) == (local[i][0],[5,5,6,11][i],local[i][2])
            for step in range(1,lim+1):
                src = advance(tab,src)
                if src == goal:
                    break
            assert src == goal and step == expected[omit][j]
    print("All four snapshots and deletion witnesses verified", flush=True)


def full(cc, no_headers):
    if not cc:
        cc = next((shutil.which(c) for c in ("cc","gcc","clang") if shutil.which(c)), None)
    if not cc:
        raise SystemExit("Use --cc with a GCC-compatible C99 compiler.")
    results = {
        "plus":    (457757180, "cffffffef"),
        "fast544": (868283039, "3fffffffef"),
        "all20":   (870439061, "ffffffffef"),
        "few19":   (882342477, "3ffffffeef"),
        "pair":    (882372165, "3ffffffeef")
    }
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / ("preloads.exe" if os.name == "nt" else "preloads")
        compile_c(cc, ROOT/"tools/preloads.c", exe, no_headers)
        for name,(states,*_) in MODELS.items():
            skip = name == "plus"
            values = [states,int(skip),*model(name)]
            out = subprocess.check_output([str(exe)], input=" ".join(map(str,values))+"\n",
                                          text=True).split()
            expected = [158,9104,0 if skip else 2441,858,*results[name]]
            assert out == list(map(str,expected)), (name,out)
            print(name, *out, flush=True)
        for folder,name,states,mode,steps,mask in (
            ("virtual","a4best",21,0,2076883260,"3ffffffffef"),
            ("virtual","a4pack24",24,0,731467204,"ffffffffffef"),
            ("sync","first661",18,1,1362747122,"fefffffef"),
            ("sync","first661",18,2,714526668,"fefdfffef")
        ):
            path = ROOT / "studies" / folder / (name+".in")
            cells = list(map(int,path.read_text(encoding="ascii").split()))
            assert len(cells)==2*states and cells.count(-1)==1
            row = " ".join(map(str,[states,mode,*cells]))+"\n"
            out = subprocess.check_output([str(exe)],input=row,text=True).split()
            counts = ([158,9104,2441,858], [158,9104,0,858], [0,0,2441,0])[mode]
            assert out == list(map(str,[*counts,steps,mask])), (name,out)
            label = "off-domain checkpoints only" if mode==2 else "targets"
            print(name, label, *out, flush=True)
        folder = ROOT / "proofs/four_windows"
        exe = exe.with_name("verify"+exe.suffix)
        compile_c(cc, folder/"verify.c", exe, no_headers)
        for case in ["omit0","omit1","omit2","omit3","local","direct"]:
            data = (folder/(case+".cfg")).read_bytes()
            out = subprocess.check_output([str(exe)], input=data).decode("ascii").strip()
            if case.startswith("omit"):
                assert out.startswith("witness ")
                assert out.split()[1:] == data.decode("ascii").splitlines()[-1].split()
            else:
                assert out.endswith("coverage=25999348907114496 / 25999348907114496 hits=0")
            print(case, out.splitlines()[-1], flush=True)


def main():
    if not __debug__:
        raise SystemExit("Use Python without -O or -OO.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studies", action="store_true", help="run just the supplementary Python studies and checksums")
    parser.add_argument("--full", action="store_true", help="include the supplementary studies and C checks")
    parser.add_argument("--cc", default=os.environ.get("CC"), help="GCC or Clang executable")
    parser.add_argument("--no-headers", action="store_true", help="Clang with CRT but no C headers")
    args = parser.parse_args()
    integrity()
    if args.studies or args.full:
        for name in ("arithmetic","sync","virtual","paths","loops","roles","edges","short","cover","pilot4"):
            print("Replaying",name,flush=True)
            script = ROOT / "studies" / name / "check.py"
            opts = ["--wide"] if name == "arithmetic" else []
            subprocess.run([sys.executable, "-B", str(script), *opts], check=True)
        if not args.full:
            print("PASS supplementary studies")
            return
    test()
    validate_windows(ROOT / 'proofs/four_windows')
    for group in ["crossing", "few242", "blank15"]:
        print("Verifying", group, flush=True)
        script = ROOT / "proofs" / group / "check.py"
        subprocess.run([sys.executable, "-B", str(script)], check=True)
    if args.full:
        full(args.cc, args.no_headers)
    print("PASS", "full" if args.full else "Python checks")


if __name__ == "__main__":
    main()
