#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RemoteFile {
    pub source: String,
    pub dataset: String,
    pub taxon: Option<String>,
    pub url: String,
    pub release: Option<String>,
    pub bytes: Option<u64>,
    pub modified: Option<String>,
}
