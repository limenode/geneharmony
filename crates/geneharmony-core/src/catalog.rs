//! The built-in list of sources and datasets, parsed from `catalog.toml`.

use std::collections::BTreeMap;

use serde::Deserialize;

const CATALOG: &str = include_str!("../catalog.toml");

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Catalog {
    pub sources: BTreeMap<String, Source>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Source {
    pub name: String,
    pub homepage: String,
    pub resolver: Resolver,
    pub listing_url: String,
    pub datasets: BTreeMap<String, Dataset>,
}

/// Which code turns this source's listing into remote files.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Resolver {
    Agr,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Dataset {
    pub format: Format,
    pub compression: Compression,
    pub select: Select,
    /// Taxon ID to the provider's species code; empty if one file covers every species.
    #[serde(default)]
    pub taxa: BTreeMap<String, String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Format {
    Tsv,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Compression {
    Gzip,
}

/// Values that identify a dataset's entries in the AGR listing.
#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Select {
    pub data_type: String,
    pub file_type: String,
    pub data_sub_type: Option<String>,
}

impl Catalog {
    pub fn parse(text: &str) -> Result<Self, toml::de::Error> {
        toml::from_str(text)
    }

    /// The catalog compiled into this build.
    pub fn builtin() -> Self {
        Self::parse(CATALOG).expect("built-in catalog.toml is valid")
    }

    pub fn dataset(&self, source: &str, dataset: &str) -> Option<&Dataset> {
        self.sources.get(source)?.datasets.get(dataset)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn builtin_catalog_has_agr_genes() {
        let catalog = Catalog::builtin();
        let gene = catalog.dataset("agr", "gene").unwrap();
        assert_eq!(gene.format, Format::Tsv);
        assert_eq!(gene.taxa.len(), 9);
        assert_eq!(gene.taxa["NCBITaxon:559292"], "SGD");
    }

    #[test]
    fn orthology_is_one_file_for_all_species() {
        let catalog = Catalog::builtin();
        let orthology = catalog.dataset("agr", "orthology").unwrap();
        assert!(orthology.taxa.is_empty());
        assert_eq!(orthology.select.data_sub_type.as_deref(), Some("COMBINED"));
    }

    #[test]
    fn misspelled_field_is_an_error() {
        let text = CATALOG.replace("compression", "compresion");
        assert!(Catalog::parse(&text).is_err());
    }
}
