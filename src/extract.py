"""Read validated private source archive directly; never extract unsafe zip paths."""
from __future__ import annotations
import csv, hashlib, io, zipfile
from pathlib import PurePosixPath, Path

EXPECTED_SHA256 = "f6e3b635517e03fb9e63efb776a81df5dfd472eb5f78e211d27b63a99cc6f449"

class Foundation:
    def __init__(self, path: Path):
        self.path = path
        self.digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if self.digest != EXPECTED_SHA256:
            raise ValueError(f"Unexpected foundation version/hash: {self.digest}")
        self.zip = zipfile.ZipFile(path)
        if self.zip.testzip():
            raise ValueError("ZIP failed integrity check")
        self.names = {}
        for full in self.zip.namelist():
            pp = PurePosixPath(full)
            if pp.is_absolute() or ".." in pp.parts or len(pp.parts)<2:
                raise ValueError(f"Invalid archive member {full}")
            rel = str(PurePosixPath(*pp.parts[1:]))
            if rel in self.names:
                raise ValueError(f"Duplicate archive member {rel}")
            self.names[rel] = full
        for r in self.csv("audit/file_hashes.csv"):
            data = self.read(r["file"])
            if len(data) != int(r["bytes"]) or hashlib.sha256(data).hexdigest() != r["sha256"]:
                raise ValueError(f"Source hash mismatch: {r['file']}")
    def read(self, relative: str) -> bytes:
        return self.zip.read(self.names[relative])
    def csv(self, relative: str, delimiter: str = ",") -> list[dict]:
        with io.TextIOWrapper(io.BytesIO(self.read(relative)), encoding="utf-8-sig", newline="") as f:
            rows = csv.DictReader(f,delimiter=delimiter)
            out=[]
            for i,row in enumerate(rows,1):
                trailing=row.pop(None, [])
                if trailing and not (delimiter==";" and trailing==[""]):
                    raise ValueError(f"Unexpected extra columns {relative}:{i}")
                if any(v is None for v in row.values()):
                    raise ValueError(f"Missing column value {relative}:{i}")
                out.append(row)
            return out
    def close(self):
        self.zip.close()
