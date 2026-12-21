use serde::Deserialize;

use crate::catalog::Dataset;
use crate::remote::RemoteFile;

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ListingEntry {
    pub s3_url: String,
    pub release_version: String,
    pub size: u64,
    pub last_modified: String,
    pub data_type: String,
    pub file_type: String,
    pub data_sub_type: Option<String>,
}

#[derive(Debug, PartialEq, Eq)]
pub enum ResolveError {
    TaxonRequired,
    UnsupportedTaxon(String),
    NotInListing,
}

pub fn resolve(
    name: &str,
    dataset: &Dataset,
    taxon: Option<&str>,
    listing: &[ListingEntry],
) -> Result<RemoteFile, ResolveError> {
    todo!()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::catalog::Catalog;

    const LISTING: &str = include_str!("/lab01/Projects/Lionel_Projects/geneharmony/agr_http/downloads.json");

    #[test]
    fn resolve_gene(taxon: Option<&str>) -> Result<RemoteFile, ResolveError> {
        let listing: Vec<ListingEntry> = serde_json:from_str(LISTING).unwrap();
        let catalog = Catalog::builtin();
        resolve("gene", catalog.dataset("agr", "gene").unwrap(), taxon, &listing)
    }
}
