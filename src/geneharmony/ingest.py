"""Decompress and parse cached AGR bulk download files.

Bulk files are stored gzipped (`.json.gz` / `.tsv.gz`). These helpers read
straight from the compressed file into memory — JSON into the parsed object,
TSV into a DataFrame — so no decompressed copy is written to disk. AGR TSV files
carry a leading block of `#` comment lines before the header, which is skipped.
Only that block is: a `#` later in the file is data (e.g. the synonym `mt-GrpE#1`).
"""

import gzip
import json
from itertools import takewhile
from pathlib import Path
from typing import Any

import pandas as pd


def load_json_gz(path: Path) -> Any:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def load_tsv_gz(path: Path, dtype: type[str] | None = None) -> pd.DataFrame:
    """Read an AGR TSV file. Only empty fields are missing; `nan` is a fly gene symbol."""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        preamble = sum(1 for _ in takewhile(_is_preamble, f))
    return pd.read_csv(
        path,
        sep="\t",
        skiprows=preamble,
        compression="gzip",
        dtype=dtype,
        keep_default_na=False,
        na_values=[""],
    )


def _is_preamble(line: str) -> bool:
    return line.startswith("#") or not line.strip()
