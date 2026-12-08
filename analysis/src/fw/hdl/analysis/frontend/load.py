"""Load RTL into a pyslang compilation (plan section 5, M1 frontend).

Old Verilog (wb_dma has a port named `int`) is compiled under a keyword shim: each
source file is wrapped in a temporary file holding

    `begin_keywords "1364-2001"
    `include "<original>"
    `end_keywords

Because the original is `include`d, slang keeps the original buffer name, so source
locations point at the real file. `Loaded.file_of` maps them back to the path the
caller gave (resolving symlinks such as the ivpm cache).
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping

import pyslang
from pyslang import driver as _drv

KEYWORD_SHIMS = ("1364-1995", "1364-2001", "1364-2001-noconfig", "1364-2005",
                 "1800-2005", "1800-2009", "1800-2012", "1800-2017", "1800-2023")


class LoadError(Exception):
    """Parse or elaboration failed; `diagnostics` holds the formatted text."""

    def __init__(self, msg: str, diagnostics: str = ""):
        super().__init__(msg + ("\n" + diagnostics if diagnostics else ""))
        self.diagnostics = diagnostics


@dataclass
class Filelist:
    files: list[str] = field(default_factory=list)
    incdirs: list[str] = field(default_factory=list)
    defines: dict[str, str | None] = field(default_factory=dict)


def read_filelist(path: str | os.PathLike) -> Filelist:
    """Minimal `.f` reader: paths, +incdir+, +define+, nested -f, // and # comments.

    Relative paths are taken relative to the filelist's directory. (The byte-preserving
    reader/rewriter lives in `fw.hdl.analysis.filelist`; this one only feeds the loader.)
    """
    out = Filelist()
    _read_filelist(Path(path), out)
    return out


def _read_filelist(path: Path, out: Filelist) -> None:
    base = path.parent
    for raw in path.read_text().splitlines():
        line = raw.split("//", 1)[0].strip()
        if not line or line.startswith("#"):
            continue
        toks = line.split()
        i = 0
        while i < len(toks):
            t = os.path.expandvars(toks[i])
            if t.startswith("+incdir+"):
                out.incdirs += [str(base / d) for d in t[len("+incdir+"):].split("+") if d]
            elif t.startswith("+define+"):
                for d in t[len("+define+"):].split("+"):
                    if d:
                        k, _, v = d.partition("=")
                        out.defines[k] = v if _ else None
            elif t in ("-f", "-F") and i + 1 < len(toks):
                i += 1
                _read_filelist(base / os.path.expandvars(toks[i]), out)
            elif t in ("-v", "-y") and i + 1 < len(toks):
                i += 1  # library files/dirs: not compiled as roots
            elif t.startswith("-") or t.startswith("+"):
                pass
            else:
                out.files.append(str(base / t))
            i += 1


@dataclass
class Loaded:
    compilation: pyslang.ast.Compilation
    driver: _drv.Driver
    top: list[str]
    files: list[str]
    warnings: list[str] = field(default_factory=list)
    _real: dict[str, str] = field(default_factory=dict, repr=False)
    _shim_dir: object = field(default=None, repr=False)  # TemporaryDirectory kept alive

    @property
    def root(self):
        return self.compilation.getRoot()

    @property
    def source_manager(self):
        return self.compilation.sourceManager

    def file_of(self, loc) -> str:
        """Caller's path for a source location (original file, never the shim)."""
        name = self.source_manager.getFileName(loc)
        real = os.path.realpath(name)
        return self._real.get(real, name)

    def line_of(self, loc) -> int:
        return self.source_manager.getLineNumber(loc)

    def top_instances(self):
        return list(self.root.topInstances)


def _quote(a: str) -> str:
    if "'" not in a:
        return "'" + a + "'"
    if '"' in a:
        raise LoadError(f"argument has both quote kinds: {a!r}")
    return '"' + a + '"'


def load(
    files: Iterable[str | os.PathLike] = (),
    *,
    filelist: str | os.PathLike | None = None,
    incdirs: Iterable[str | os.PathLike] = (),
    defines: Mapping[str, str | None] | None = None,
    top: str | Iterable[str] | None = None,
    params: Mapping[str, object] | None = None,
    keyword_shim: str | None = None,
    warnings: bool = False,
    extra_args: Iterable[str] = (),
) -> Loaded:
    """Parse and elaborate. Any error raises LoadError with formatted diagnostics.

    params: top-level overrides (`-G name=value`), e.g. {"rf_addr": "4'hb"}.
    keyword_shim: e.g. "1364-2001" to compile each file under `begin_keywords.
    warnings: when False, slang runs with -Wnone; when True, warnings are collected.
    """
    fl = read_filelist(filelist) if filelist else Filelist()
    src = [str(f) for f in fl.files] + [str(f) for f in files]
    if not src:
        raise LoadError("no source files")
    inc = [str(d) for d in fl.incdirs] + [str(d) for d in incdirs]
    dfs = dict(fl.defines)
    dfs.update(defines or {})
    tops = [top] if isinstance(top, str) else list(top or [])

    real = {os.path.realpath(f): f for f in src}
    shim_dir = None
    compiled = src
    if keyword_shim:
        if keyword_shim not in KEYWORD_SHIMS:
            raise LoadError(f"unknown keyword_shim {keyword_shim!r}")
        shim_dir = tempfile.TemporaryDirectory(prefix="fwa-shim-")
        compiled = []
        for i, f in enumerate(src):
            p = Path(shim_dir.name) / f"{i:04d}_{Path(f).name}"
            p.write_text(f'`begin_keywords "{keyword_shim}"\n'
                         f'`include "{os.path.abspath(f)}"\n`end_keywords\n')
            compiled.append(str(p))
        # Includes from inside the originals resolve relative to their own directory.
        inc = inc + sorted({os.path.dirname(os.path.abspath(f)) for f in src})

    args = ["fw-hdl-analyze"]
    for d in inc:
        args += ["-I", d]
    for k, v in dfs.items():
        args += ["-D", k if v is None else f"{k}={v}"]
    for t in tops:
        args += ["--top", t]
    for k, v in (params or {}).items():
        args += ["-G", f"{k}={v}"]
    if not warnings:
        args.append("-Wnone")
    args += list(extra_args) + compiled

    d = _drv.Driver()
    d.addStandardArgs()
    if not d.parseCommandLine(" ".join(_quote(a) for a in args), _drv.CommandLineOptions()):
        raise LoadError("bad command line: " + " ".join(args))
    if not d.processOptions():
        raise LoadError("bad options: " + " ".join(args))
    parsed = d.parseAllSources()
    comp = d.createCompilation()
    diags = comp.getAllDiagnostics()
    errs = [x for x in diags if x.isError()]
    if not parsed or errs:
        text = pyslang.DiagnosticEngine.reportAll(comp.sourceManager, diags)
        raise LoadError(f"{len(errs)} error(s) loading {len(src)} file(s)", text)
    warn = []
    if warnings and diags:
        warn = [w for w in pyslang.DiagnosticEngine.reportAll(comp.sourceManager, diags)
                .split("\n\n") if w.strip()]
    return Loaded(compilation=comp, driver=d, top=tops, files=src, warnings=warn,
                  _real=real, _shim_dir=shim_dir)
