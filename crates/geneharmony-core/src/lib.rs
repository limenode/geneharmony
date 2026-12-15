//! Gene normalization and annotation logic, independent of Python and the CLI.

pub mod index;
pub mod taxa;
pub mod tsv;

pub const VERSION: &str = env!("CARGO_PKG_VERSION");
