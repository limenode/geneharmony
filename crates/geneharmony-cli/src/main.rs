use clap::Parser;

/// Normalize gene identifiers and annotate gene sets.
#[derive(Parser)]
#[command(name = "geneharmony", version = geneharmony_core::VERSION, arg_required_else_help = true)]
struct Cli {}

fn main() {
    Cli::parse();
}
