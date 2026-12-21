"""Corpus fermé : fichiers autorisés et passages stables."""
from dataclasses import dataclass, asdict
import hashlib
from pathlib import Path
from .config import CORPUS
import re

@dataclass(frozen=True)
class Passage:
    id: str
    path: str
    start: int
    end: int
    text: str

    def format(self):
        numbered = "\n".join(f"{i}: {s}" for i,s in enumerate(self.text.splitlines(),self.start))
        return f"[{self.id}] {self.path}:{self.start}-{self.end}\n{numbered}"

    def meta(self):
        return {k:v for k,v in asdict(self).items() if k != "text"}

class Corpus:
    def __init__(self, root=CORPUS):
        self.root = Path(root)
        self.files = {}
        for file in sorted(self.root.rglob("*")):
            if file.is_file() and not file.is_symlink() and file.suffix in {".py",".md"}:
                self.files[file.relative_to(self.root).as_posix()] = file.read_text(encoding="utf-8").splitlines()
        self.passages = []
        for path, lines in self.files.items():
            for i in range(0,len(lines),20):
                last = min(len(lines),i+28)
                self.passages.append(Passage(f"P{len(self.passages)+1:03}",path,i+1,last,"\n".join(lines[i:last])))
                if last == len(lines): break
        self.by_id = {p.id:p for p in self.passages}
        self.digest = hashlib.sha256("\n".join(p.format() for p in self.passages).encode()).hexdigest()

    def read(self, path, start=1, end=28):
        if not isinstance(path,str) or path not in self.files: raise ValueError("Fichier absent du corpus autorisé.")
        if type(start) is not int or type(end) is not int or not 1<=start<=end<=len(self.files[path]) or end-start>=80:
            raise ValueError("Plage invalide (1 à 80 lignes, dans le fichier).")
        lines = self.files[path]
        index = list(self.files).index(path)+1
        return Passage(f"R{index:02}-{start}-{end}",path,start,end,"\n".join(lines[start-1:end]))

    def symbol(self, name):
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,80}",name):
            raise ValueError("Nom de symbole Python invalide.")
        pattern = re.compile(r"\b"+re.escape(name)+r"\b")
        definitions, uses = [], []
        for path,lines in self.files.items():
            if not path.endswith(".py"): continue
            for i,line in enumerate(lines,1):
                if pattern.search(line):
                    group = definitions if re.search(r"\b(?:def|class)\s+"+re.escape(name)+r"\b",line) else uses
                    group.append(self.read(path,max(1,i-2),min(len(lines),i+5)))
        unique = {p.id:p for p in definitions+uses}
        return list(unique.values())[:10]
