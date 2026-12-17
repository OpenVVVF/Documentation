"""Tests for the kicad-cli export helpers (kicad-cli itself mocked)."""

import csv
import subprocess
import zipfile

from hwrelease import kicad


def test_export_bom_groups_by_value_and_dnp(tmp_path, monkeypatch):
    """Regression: grouping by "Value" alone lets a single DNP symbol flag the
    whole grouped row as DNP (KiCad behaviour), and BOMManager's parser then
    drops the populated rows of that value too. The export must group by
    "Value,DNP" so populated and DNP symbols land in separate rows."""
    captured = {}

    def fake_kicad(args, **kwargs):
        captured["args"] = args
        out = tmp_path / args[args.index("-o") + 1]
        out.write_text("dummy")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(kicad, "kicad", fake_kicad)
    assert kicad.export_bom(tmp_path / "b.kicad_sch", tmp_path / "b.csv")
    args = captured["args"]
    assert args[args.index("--group-by") + 1] == "Value,DNP"
    # the DNP column must be exported for the split rows to be distinguishable
    assert "DNP" in kicad._BOM_FIELDS


def test_export_pcba_writes_matched_bom_placement_and_zip(tmp_path, monkeypatch):
    def fake_pos(pcb, out):
        out.write_text(
            "Ref,Val,Package,PosX,PosY,Rot,Side\n"
            "C1,100nF,C_0603,10,20,90,top\n"
            "C2,100nF,C_0603,11,21,180,top\n"
            "C3,1uF,C_0603,12,22,0,bottom\n"
            "J1,Conn,Terminal,30,40,270,top\n"
        )
        return True

    class Database:
        def lookup(self, footprint, value):
            return {"mpn": "MPN-100N", "lcsc_part": "C123"}

    monkeypatch.setattr(kicad, "export_pos", fake_pos)
    bom = tmp_path / "board.csv"
    bom.write_text(
        "Designator,Designation,Footprint,Quantity,DNP,Exclude from BOM\n"
        "\"C1,C2\",100nF,C_0603,2,,\n"
        "C3,1uF,C_0603,1,DNP,\n"
        "J1,Conn,Terminal,1,,1\n"
    )
    assembly = tmp_path / "board-assembly-bom.csv"
    placement = tmp_path / "board-placement.csv"
    package = tmp_path / "board-pcba.zip"
    assert kicad.export_pcba(tmp_path / "board.kicad_pcb", bom, package,
                             assembly, placement, db=Database())
    with open(assembly, newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows == [
        ["Comment", "Designator", "Footprint", "LCSC Part #"],
        ["MPN-100N", "C1,C2", "C_0603", "C123"],
    ]
    with open(placement, newline="") as handle:
        rows = list(csv.reader(handle))
    assert [row[0] for row in rows] == ["Designator", "C1", "C2"]
    assert rows[1][3] == "Top"
    with zipfile.ZipFile(package) as archive:
        assert set(archive.namelist()) == {assembly.name, placement.name}
