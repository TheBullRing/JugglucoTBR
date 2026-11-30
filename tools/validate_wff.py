"""Validates every watchface.xml (digital + analog) against the vendored official WFF v2 XSD.

Run: python tools/validate_wff.py     (needs: pip install xmlschema)
Exit code 0 = valid. Also runs a negative test per file to prove the validator really rejects bad input.
"""
import sys
from pathlib import Path

import xmlschema

ROOT = Path(__file__).resolve().parent.parent
XSD = ROOT / "tools" / "wff-schema" / "v2" / "watchface.xsd"
# (module, element that gets a bogus attribute in the negative test)
FACES = [("app-digital", "<DigitalClock "), ("app-analog", "<AnalogClock ")]

schema = xmlschema.XMLSchema11(str(XSD))
failed = False
for module, clock in FACES:
    xml = ROOT / module / "src" / "main" / "res" / "raw" / "watchface.xml"
    errors = list(schema.iter_errors(str(xml)))
    print(f"[{module}] errors:", len(errors))
    for e in errors[:5]:
        print(str(e)[:900])
        print("---")

    bad = xml.read_text(encoding="utf-8").replace(clock, clock + 'bogus="1" ', 1)
    neg = len(list(schema.iter_errors(bad)))
    print(f"[{module}] negative test errors (expect > 0):", neg)
    failed = failed or bool(errors) or neg == 0

sys.exit(1 if failed else 0)
