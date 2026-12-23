"""Conta os testes dos relatórios JUnit e mostra as falhas no log do CI."""

import sys
from pathlib import Path
from xml.etree import ElementTree

total = failed = skipped = 0
for report in Path(sys.argv[1]).rglob("TEST-*.xml"):
    for case in ElementTree.parse(report).getroot().iter("testcase"):  # noqa: S314 - gerado pelo próprio build
        total += 1
        skipped += case.find("skipped") is not None
        for failure in [*case.findall("failure"), *case.findall("error")]:
            failed += 1
            print(f"FALHOU {case.get('classname')}.{case.get('name')}\n{(failure.text or '')[:3000]}\n")
print(f"testes={total} falhas={failed} pulados={skipped}")
