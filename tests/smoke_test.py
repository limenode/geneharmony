"""Offline smoke test: imports the package and exercises the gene index and cache.

Run with `python tests/smoke_test.py`. Makes no network requests.
"""

import gzip
import tempfile
from pathlib import Path

import pandas as pd
import pyarrow as pa

from geneharmony import AGRDataset, Annotator, TaxonField, resolve_taxon, taxon_mapper
from geneharmony.ingest import load_tsv_gz
from geneharmony.normalizer import (
    as_queries,
    build_gene_index,
    read_gene_index,
    save_gene_index,
)
from geneharmony.store import read_metadata, read_parquet, write_parquet

RECORDS = pd.DataFrame(
    {
        "GeneId": ["HGNC:11998", "MGI:98834", "HGNC:1100"],
        "GeneSymbol": ["TP53", "Trp53", "BRCA1"],
        "GeneSynonyms": ["p53|LFS1", "p53", None],
        "GeneSystematicName": [None, None, None],
        "GeneSecondaryIds": [None, "MGI:0000001", None],
        "GeneCrossReferences": ["NCBI_Gene:7157|PANTHER:PTHR11447", "NCBI_Gene:22059", None],
        "Taxon": ["NCBITaxon:9606", "NCBITaxon:10090", "NCBITaxon:9606"],
    },
    dtype=str,
)

GENE_TSV = """\
##########
# Data type: Gene

# Species: Homo sapiens, Drosophila melanogaster
##########
GeneId\tGeneSymbol\tGeneSynonyms\tGeneSystematicName\tGeneSecondaryIds\tGeneCrossReferences
HGNC:19696\tGRPEL1\tmt-GrpE#1|HMGE\t\t\tNCBI_Gene:80273
FB:FBgn0036414\tnan\tNan\tCG5842\t\t
"""


def main() -> None:
    assert resolve_taxon("mouse").id == "NCBITaxon:10090"
    assert taxon_mapper(TaxonField.COMMON_NAME)("NCBITaxon:9606") == "human"
    assert f"{AGRDataset.PHENOTYPES}.parquet" == "phenotypes.parquet"

    assert as_queries("TP53") == ["TP53"]
    assert as_queries(pd.Series(["TP53", None, "BRCA1"], dtype="str")) == ["TP53", "BRCA1"]
    assert as_queries(g for g in ("TP53", None)) == ["TP53"]
    assert as_queries(pd.DataFrame({"g": ["TP53", None]})["g"]) == ["TP53"]  # None -> NaN
    assert as_queries(pa.chunked_array([["TP53"], [None, "BRCA1"]])) == ["TP53", "BRCA1"]
    for bad in (pd.DataFrame({"g": ["TP53"]}), 7157, ["TP53", 7157], b"TP53", pa.array([1])):
        try:
            as_queries(bad)  # pyright: ignore[reportArgumentType]
        except TypeError:
            pass
        else:
            raise AssertionError(f"as_queries accepted {bad!r}")

    index = build_gene_index(RECORDS)
    df = index.lookup(["TP53", "p53", "NCBI_Gene:22059", "PANTHER:PTHR11447", "nope"])
    assert df["GeneId"].tolist()[:3] == ["HGNC:11998", "HGNC:11998", "MGI:98834"], df
    assert df["match_kind"].tolist()[:3] == ["OFFICIAL_SYMBOL", "SYNONYM", "CROSS_REFERENCE"]
    assert df["match_kind"].iloc[3:].isna().all(), "excluded xref and miss must not match"

    mouse = index.lookup("p53", taxon="mouse", limit=None)
    assert mouse["GeneId"].tolist() == ["MGI:98834"], mouse
    assert index.lookup("tp53", case_insensitive=True)["GeneId"].iloc[0] == "HGNC:11998"

    with tempfile.TemporaryDirectory() as tmp:
        cache = Path(tmp)

        tsv = cache / "gene.tsv.gz"
        tsv.write_bytes(gzip.compress(GENE_TSV.encode()))
        genes = load_tsv_gz(tsv, dtype=str)
        assert genes["GeneSynonyms"].tolist() == ["mt-GrpE#1|HMGE", "Nan"], genes
        assert genes["GeneCrossReferences"].iloc[0] == "NCBI_Gene:80273", "'#' cut the row short"
        assert genes["GeneCrossReferences"].isna().tolist() == [False, True], "empty means missing"
        found = build_gene_index(genes).lookup(["nan", "mt-GrpE#1"])
        assert found["GeneId"].tolist() == ["FB:FBgn0036414", "HGNC:19696"], found
        assert found["match_kind"].tolist() == ["OFFICIAL_SYMBOL", "SYNONYM"], found

        path = cache / "gene_index.parquet"
        save_gene_index(index, path, {"geneharmony_version": "test"})
        assert read_metadata(path) == {"geneharmony_version": "test"}
        assert read_gene_index(RECORDS, path).lookup(["BRCA1"]).equals(index.lookup(["BRCA1"]))

        write_parquet(RECORDS, cache / "records.parquet", metadata={"agr_release": "1.0"})
        assert read_parquet(cache / "records.parquet").equals(RECORDS)

        with Annotator(cache) as ann:
            ann._index = index
            assert ann.normalize(pd.Index(["BRCA1"]))["GeneId"].iloc[0] == "HGNC:1100"
            base = ann.normalize(["TP53", "BRCA1"])
            assert ann.annotate(base).equals(base)
            assert ann.annotate(("TP53", "BRCA1")).equals(base)

            notes = pd.DataFrame(
                {"symbol": ["TP53", "TP53", "BRCA1"], "note": ["a", "b", "c"], "refs": [[1], [2], [3]]}
            )
            ann.ingest_annotation(notes, "notes", gene_id_column="symbol")
            once = ann.annotate(["TP53", "BRCA1"], "notes")
            assert len(once) == 3 and once["has.notes"].all()
            twice = ann.annotate(once, "notes")
            assert twice.equals(once), "re-annotating must replace columns, not add rows"

    print("smoke test passed")


if __name__ == "__main__":
    main()
