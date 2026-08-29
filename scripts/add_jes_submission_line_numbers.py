from __future__ import annotations

import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ET.register_namespace("w", W_NS)


def add_line_numbers(src: Path, dst: Path) -> None:
    with zipfile.ZipFile(src, "r") as zin, tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tf:
        tmp = Path(tf.name)
    try:
        with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename == "word/document.xml":
                    root = ET.fromstring(data)
                    sect = root.find(f".//{{{W_NS}}}sectPr")
                    if sect is None:
                        raise RuntimeError(f"No section properties in {src}")
                    old = sect.find(f"{{{W_NS}}}lnNumType")
                    if old is not None:
                        sect.remove(old)
                    # Pandoc may omit section page geometry.  JES asks for a
                    # simple single-column manuscript; encode Letter/1-inch
                    # geometry explicitly so renderers and line numbering
                    # agree on the same page model.
                    pg_sz = sect.find(f"{{{W_NS}}}pgSz")
                    if pg_sz is None:
                        pg_sz = ET.Element(f"{{{W_NS}}}pgSz")
                        sect.insert(0, pg_sz)
                    pg_sz.set(f"{{{W_NS}}}w", "12240")
                    pg_sz.set(f"{{{W_NS}}}h", "15840")
                    pg_mar = sect.find(f"{{{W_NS}}}pgMar")
                    if pg_mar is None:
                        pg_mar = ET.Element(f"{{{W_NS}}}pgMar")
                        sect.insert(1, pg_mar)
                    for name in ("top", "right", "bottom", "left"):
                        pg_mar.set(f"{{{W_NS}}}{name}", "1440")
                    pg_mar.set(f"{{{W_NS}}}header", "720")
                    pg_mar.set(f"{{{W_NS}}}footer", "720")
                    pg_mar.set(f"{{{W_NS}}}gutter", "0")
                    ln = ET.Element(f"{{{W_NS}}}lnNumType", {f"{{{W_NS}}}countBy": "1", f"{{{W_NS}}}restart": "newPage", f"{{{W_NS}}}distance": "360"})
                    sect.append(ln)
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                zout.writestr(info, data)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(tmp), str(dst))
    finally:
        tmp.unlink(missing_ok=True)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: add_jes_submission_line_numbers.py INPUT.docx OUTPUT.docx")
    add_line_numbers(Path(sys.argv[1]), Path(sys.argv[2]))


if __name__ == "__main__":
    main()
