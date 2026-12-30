#!/usr/bin/env python3
"""Fork kapısı: orijinal testleri fork katmanı açıkken çalıştırır.

Orijinal testler CI'da UUPM_ORIJINAL=1 ile, yani orijinal davranışla koşar. Bu betik aynı testleri
kullanıcının gerçekten gördüğü hâlle koşar. Yalnızca aşağıda gerekçesi yazılı farklara izin verir:
yeni bir hata da, artık geçen bir test de kapıyı kırmızı yapar.

    python scripts/fork-gate.py            # denetle
    python scripts/fork-gate.py --approve  # arama ölçümleri geçiyorsa kod parmak izini yenile
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "src/ui-ux-pro-max/scripts/tests"
EXPECTED = {
    "test_core_data_quality.TestStoreProducts.test_medical_store_keeps_the_medical_fonts":
        "Orijinal çift yorgun bir yazı tipi kullanıyor; yerine Türkçesi tam 'Eczane' çifti geliyor.",
    "test_data_contracts.TestReasoningContract.test_representative_new_products_generate_traceable_sources":
        "Yazı tipleri sabit tablodan değil, projeye göre değişen havuzdan geliyor.",
    "test_design_system_mode.TestEndToEndCoherence.test_explicit_light_theme_overrides_a_dark_product_default":
        "Geliştirici araçları istenmedikçe koyu temayla başlamıyor.",
    "test_rtl_support.RtlFilterTest.test_filtered_out_top_hit_does_not_hide_the_rest":
        "İlk üç stilden yorgun olanlar elendiği için sıralama farklı.",
}


def gate():
    os.environ["UUPM_ORIJINAL"] = "0"
    os.environ["UUPM_HISTORY"] = "off"  # Sonuç, çalışan kişinin projelerine bağlı olmasın.
    sys.path.insert(0, str(TESTS.parent))
    result = unittest.TextTestRunner(stream=open(os.devnull, "w", encoding="utf-8")).run(
        unittest.defaultTestLoader.discover(str(TESTS), pattern="test_*.py"))
    failed = {}
    for test, trace in result.failures + result.errors:
        failed.setdefault(getattr(test, "test_case", test).id(), trace)
    unexpected, solved = sorted(failed.keys() - EXPECTED.keys()), sorted(EXPECTED.keys() - failed.keys())
    for name in unexpected:
        print(f"BEKLENMEYEN HATA {name}\n{failed[name]}", file=sys.stderr)
    for name in solved:
        print(f"ARTIK GEÇİYOR, listeden çıkar: {name}", file=sys.stderr)
    if unexpected or solved or not result.testsRun:
        return 1
    print(f"Fork kapısı geçti: {result.testsRun} test, gerekçesi yazılı {len(EXPECTED)} fark.")
    return 0


def approve():
    """Parmak izi kodun değiştiğini söyler; ölçüm sınırları yine tutmak zorundadır."""
    script = ROOT / "scripts/evaluate-relevance.py"
    env = {**os.environ, "UUPM_ORIJINAL": "1", "PYTHONUTF8": "1"}
    target = TESTS / "fixtures/relevance-thresholds.json"
    before = target.read_text(encoding="utf-8")
    current = subprocess.run(
        [sys.executable, "-c", "import importlib.util as u; s=u.spec_from_file_location('e', r'%s'); "
         "m=u.module_from_spec(s); s.loader.exec_module(m); print(m.runtime_fingerprint())" % script],
        cwd=script.parent, env={**env, "PYTHONPATH": str(script.parent)}, capture_output=True, text=True, check=True).stdout.strip()
    old = json.loads(before)["runtimeFingerprint"]
    target.write_text(before.replace(old, current), encoding="utf-8", newline="\n")
    done = subprocess.run([sys.executable, str(script)], env=env, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        target.write_text(before, encoding="utf-8", newline="\n")
        print(done.stderr, file=sys.stderr)
        return 1
    print("Arama ölçümleri geçti, parmak izi yenilendi. Şimdi: npm --prefix cli run sync:assets")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    raise SystemExit(approve() if "--approve" in sys.argv[1:] else gate())
