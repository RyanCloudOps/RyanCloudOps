"""Comprueba que los SVG que enlazan los README existen, son XML válido y tienen versión clara y oscura. Uso: python tools/check.py

También lista los SVG de assets/ que el README del perfil no usa (solo aviso). Sale con código 1 si hay errores.
"""
import re, sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
READMES = [ROOT / "README.md", *sorted((ROOT / "archive").glob("README-*.md"))]

def linked(readme):
    """Rutas locales de src y srcset, relativas a la carpeta del README."""
    urls = re.findall(r'(?:src|srcset)="([^"]+)"', readme.read_text(encoding="utf-8"))
    return {(readme.parent / u).resolve() for u in urls if not re.match(r"[a-z]+:", u)}

def main():
    errors, used = [], {r: linked(r) for r in READMES}
    for readme, files in used.items():
        errors += [f"{readme.relative_to(ROOT).as_posix()}: falta {f.name}" for f in sorted(files) if not f.is_file()]
    svgs = sorted((ROOT / "assets").glob("*.svg"))
    for f in svgs:
        try: ET.parse(f)
        except ET.ParseError as e: errors.append(f"assets/{f.name}: XML no válido ({e})")
    names = {f.name for f in svgs}
    for f in svgs:
        base, _, theme = f.stem.rpartition("-")
        other = {"dark": "light", "light": "dark"}.get(theme)
        if other and f"{base}-{other}.svg" not in names: errors.append(f"assets/{f.name}: falta la versión {other}")
    for f in svgs:
        if f not in used[READMES[0]]: print(f"sin uso: assets/{f.name}")
    for e in errors: print("ERROR", e)
    print(f"{len(svgs)} SVG revisados, {len(errors)} errores")
    return bool(errors)

if __name__ == "__main__": sys.exit(main())
