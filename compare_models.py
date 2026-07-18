# -*- coding: utf-8 -*-
"""对比测试：PP-FormulaNet_plus-L vs UniMERNet base，打印体 + 模拟手写体。"""
import glob
import logging
import os
import time

logging.basicConfig(level=logging.WARNING, format="%(asctime)s - %(levelname)s - %(message)s")
logging.getLogger("pp_formula_recognizer").setLevel(logging.INFO)
logging.getLogger("local_recognizer").setLevel(logging.INFO)

from pp_formula_recognizer import PPFormulaRecognizer
from local_recognizer import LocalRecognizer

EXPECT = {
    "p1_quadratic": "x=\\frac{-b\\pm\\sqrt{b^2-4ac}}{2a}",
    "p2_gaussian": "\\int_0^\\infty e^{-x^2}dx=\\frac{\\sqrt{\\pi}}{2}",
    "p3_basel": "\\sum_{n=1}^{\\infty}\\frac{1}{n^2}=\\frac{\\pi^2}{6}",
    "p4_schrodinger": "i\\hbar\\frac{\\partial}{\\partial t}\\Psi=-\\frac{\\hbar^2}{2m}\\nabla^2\\Psi",
    "p5_euler": "e^{i\\pi}+1=0",
    "h1_emc": "E=mc^2",
    "h2_pyth": "a^2+b^2=c^2",
    "h3_circle": "x^2+y^2=r^2",
    "h4_emc_noisy": "E=mc^2",
}


def norm(s: str) -> str:
    return (s or "").replace(" ", "").replace("\\left", "").replace("\\right", "").replace("\\,", "").replace("\\;", "").replace("\\!", "").lower()


def main():
    images = sorted(glob.glob("tests_images/*.png"))
    pp = PPFormulaRecognizer()
    uni = LocalRecognizer()

    print(f"{'图片':<18} {'期望':<38}")
    rows = []
    for path in images:
        name = os.path.splitext(os.path.basename(path))[0]
        enhance = name.startswith("h")
        t0 = time.perf_counter()
        pp_latex, _ = pp.predict(path, enhance_handwriting=enhance)
        t1 = time.perf_counter()
        uni_latex, _ = uni.predict(path, enhance_handwriting=enhance)
        t2 = time.perf_counter()
        rows.append((name, EXPECT.get(name, ""), pp_latex, uni_latex, t1 - t0, t2 - t1))

    for name, expect, pp_latex, uni_latex, pp_t, uni_t in rows:
        pp_ok = "✓" if norm(pp_latex) == norm(expect) else "✗"
        uni_ok = "✓" if norm(uni_latex) == norm(expect) else "✗"
        print("=" * 100)
        print(f"[{name}] 期望: {expect}")
        print(f"  PP-FormulaNet {pp_ok} ({pp_t:.1f}s): {pp_latex}")
        print(f"  UniMERNet    {uni_ok} ({uni_t:.1f}s): {uni_latex}")
    print("=" * 100)

    pp_score = sum(1 for n, e, p, u, *_ in rows if norm(p) == norm(e))
    uni_score = sum(1 for n, e, p, u, *_ in rows if norm(u) == norm(e))
    print(f"精确匹配（忽略空格/定界符）: PP-FormulaNet {pp_score}/{len(rows)}, UniMERNet {uni_score}/{len(rows)}")


if __name__ == "__main__":
    main()
