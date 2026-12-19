# Kew Tree of Life Explorer v4.0. Usage: Rscript kew.R OUTPUT [ORDER,...|all] [LEVEL] [PROJECT_TSV]
library(ape)
args <- commandArgs(trailingOnly = TRUE)
if (!length(args) || length(args) > 4) stop("Expected OUTPUT [ORDER,...|all] [all|order|family|species] [PROJECT_TSV]")
output <- args[1]
scope <- if (length(args) >= 2) args[2] else "all"
level <- if (length(args) >= 3) args[3] else "all"
levels_all <- c("order", "family", "species")
if (!level %in% c(levels_all, "all")) stop("Invalid taxonomic level")
levels_to_draw <- if (level == "all") levels_all else level
if (file.exists(output)) stop("Choose a new output directory: ", output)
script <- sub("^--file=", "", grep("^--file=", commandArgs(), value = TRUE)[1])
script_dir <- dirname(normalizePath(script))
source(file.path(script_dir, "kew_plot.R"), encoding = "UTF-8")
source(file.path(script_dir, "event_markers.R"), encoding = "UTF-8")

base_url <- "https://sftp.kew.org/pub/treeoflife/releases/4.0/"
hashes <- c(
  "sequence_manifest.txt" = "972b0fa4c4bd1ee3206167565ec697a3e765971a53014bd4208e2b249eaa7eb5",
  "specimen_manifest.txt" = "9836d93eb194cbbfefc413d70e524b666b647cfcf08a65a93a94287184feb4e9",
  "tree/species/treeoflife.4.0.tree" = "ff2cdf88a6f46da1f4155b36a4d9a96a838d415f9d609b8c8a284019f6e11b20",
  "tree/species/treeoflife.4.0.family.tree" = "1d520c07218df84df2858e349efc2c6f517253a0c63f2549257e657ccd84176e",
  "tree/species/treeoflife.4.0.order.tree" = "4338a16ff2599cad74f0c1be5d9bb1c821b015dbcb42330e3d85d1e1a14adcd0",
  "gene_manifest.txt" = "1f3fca3b1acfac4c2efcadd6fce0db520be017db0aaf9e856b399923178c42b8"
)
cache <- file.path(tools::R_user_dir("plant-nuclear-phylogeny", "cache"), "kew-4.0")
dir.create(cache, recursive = TRUE, showWarnings = FALSE)
options(timeout = max(240, getOption("timeout")))
fetch <- function(path) {
  target <- file.path(cache, basename(path))
  valid <- function(f) file.exists(f) && digest::digest(file = f, algo = "sha256") == hashes[[path]]
  if (!valid(target)) {
    tmp <- tempfile(tmpdir = cache)
    on.exit(unlink(tmp))
    download.file(paste0(base_url, path), tmp, mode = "wb")
    if (!valid(tmp)) stop("Kew release checksum mismatch: ", path)
    if (!file.rename(tmp, target) && !valid(target)) stop("Cannot save ", target)
  }
  target
}
files <- vapply(names(hashes), fetch, character(1))
read_table <- function(f) read.delim(f, quote = "", colClasses = "character",
                                     fileEncoding = "UTF-8-BOM", na.strings = NULL)
seqs <- read_table(files[1])
genes <- read_table(files[6])
stopifnot(nrow(genes) == 353, !anyDuplicated(genes$Gene_ID), all(genes$In_tree == "Y"))
specimens <- sub("\t.*", "", readLines(files[2], encoding = "UTF-8")[-1])
stopifnot(identical(sort(seqs$Species_name), sort(specimens)))
trees <- list(order = read.tree(files[5]), family = read.tree(files[4]), species = read.tree(files[3]))
outgroups <- c("Gnetales", "Ephedrales", "Pinales", "Ginkgoales", "Cycadales")
order_of <- function(labels) sub("_.*", "", labels)
orders <- setdiff(trees$order$tip.label, outgroups)
selected <- if (scope == "all") orders else unique(trimws(strsplit(scope, ",", fixed = TRUE)[[1]]))
unknown <- setdiff(selected, orders)
if (!length(selected) || length(unknown)) stop("Order outside Kew 4.0 angiosperms: ", paste(unknown, collapse = ", "))

# Preserve hyphenated names, infraspecific ranks and multi-run accessions.
raw <- trees$species$tip.label
key <- paste(gsub("[- ]", "_", seqs$Species_name), seqs$Sequence_ID, sep = "_")
tip_key <- sub("^[^_]+_[^_]+_", "", raw)
idx <- match(tip_key, key)
# The manifest refines the genus-only label of this one release 4.0 specimen.
exception <- tip_key == "Papuasicyos_sp._ERR7619721"
idx[exception] <- match("Papuasicyos_belensis_ERR7619721", key)
stopifnot(length(raw) == 20485, !anyNA(idx), !anyDuplicated(idx), length(idx) == nrow(seqs))
samples <- data.frame(original = raw, order = order_of(raw), family = sub("^[^_]+_([^_]+)_.*", "\\1", raw),
                      full_name = seqs$Species_name[idx], accession = seqs$Sequence_ID[idx],
                      match = ifelse(exception, "manifest_refinement", "exact"))
samples$species <- sub("^([^ ]+ [^ ]+).*", "\\1", samples$full_name)
samples$status <- ifelse(samples$order %in% outgroups, "outgroup", "outside_scope")
angio <- samples[!samples$order %in% outgroups, ]
stopifnot(nrow(angio) == 20475, length(unique(angio$species)) == 20375,
          length(orders) == 64, setequal(angio$order, orders), length(unique(angio$family)) == 417,
          setequal(angio$family, sub("^[^_]+_", "", trees$family$tip.label[!order_of(trees$family$tip.label) %in% outgroups])))
in_scope <- which(samples$order %in% selected)
# Select an actual tip rather than synthesizing a node for a species.
priority <- order(samples$full_name != samples$species, samples$original, method = "radix")
representative <- priority[!duplicated(samples$species[priority])]
keep <- intersect(in_scope, representative)
samples$status[in_scope] <- "duplicate"
samples$status[keep] <- "retained"
taxa <- samples[keep, ]
message("Kew 4.0 verified: ", length(selected), " orders, ", length(unique(taxa$family)),
        " families, ", nrow(taxa), " species; ", length(in_scope) - nrow(taxa), " extra samples.")

highlight <- character()
if (length(args) == 4) {
  project <- read_table(args[4])
  if (!all(c("id", "scientific_name") %in% names(project))) stop("Expected id and scientific_name")
  names_in <- trimws(gsub("_", " ", project$scientific_name, fixed = TRUE))
  matched <- names_in %in% taxa$species & !grepl(" sp\\.$", names_in)
  highlight <- unique(names_in[matched])
  matches <- data.frame(id = project$id, scientific_name = names_in,
                        status = ifelse(matched, "species_name_match", "unmatched"))
}

parent <- dirname(output)
dir.create(parent, recursive = TRUE, showWarnings = FALSE)
stage <- tempfile("kew-", tmpdir = parent)
if (!dir.create(stage)) stop("Cannot create temporary results in ", parent)
save_table <- function(data, name) {
  write.table(data, file.path(stage, name), sep = "\t", quote = FALSE, row.names = FALSE, fileEncoding = "UTF-8")
}
save_table(samples, "samples.tsv")
save_table(data.frame(url = paste0(base_url, names(hashes)), sha256 = unname(hashes)), "sources.tsv")
if (length(args) == 4) save_table(matches, "project_matches.tsv")
python <- if (nzchar(Sys.which("python"))) "python" else "python3"
layers <- function(action) {
  cmd <- c("-B", "-X", "utf8", shQuote(file.path(script_dir, "kew_layers.py")), action,
           shQuote(stage), if (length(args) == 4) shQuote(args[4]))
  if (system2(python, cmd) != 0) stop("Failed to process Kew events")
}
layers("prepare")
events <- read_table(file.path(stage, "layers.tsv"))
audit <- list()
summaries <- c()
for (rank in levels_to_draw) {
  original <- trees[[rank]]
  labels <- original$tip.label
  groups <- order_of(labels)
  # Select the same specimens' families without moving branches on the family tree.
  if (rank == "family") groups[labels == "Malpighiales_Apodanthaceae"] <- "Cucurbitales"
  # One selected order has no internal relationships. Show its position on the full order tree.
  context <- rank == "order" && length(selected) == 1
  chosen <- if (context) orders else selected
  tips <- if (rank == "species") keep else which(groups %in% chosen)
  displayed <- switch(rank, order = labels[tips], family = sub("^[^_]+_", "", labels[tips]),
                      species = gsub(" ", "_", taxa$species, fixed = TRUE))
  if (rank == "family") stopifnot(setequal(displayed, taxa$family))
  tree <- keep.tip(original, tips)
  tree$node.label <- NULL
  stopifnot(identical(tree$tip.label, labels[tips]), !anyDuplicated(displayed))
  tree$tip.label <- displayed
  tree <- reorder(tree, "cladewise")
  mark <- if (context) groups[tips] %in% selected else
    if (rank == "species") taxa$species %in% highlight else rep(FALSE, length(tips))
  prefix <- file.path(stage, rank)
  write.tree(tree, paste0(prefix, ".nwk"))
  saved <- read.tree(paste0(prefix, ".nwk"))
  stopifnot(identical(saved$tip.label, displayed), identical(saved$edge, tree$edge))
  tip_groups <- if (rank == "species" && length(selected) == 1) taxa$family else groups[tips]
  projected <- project_kew(tree, events[events$rank == rank, ])
  audit[[rank]] <- projected
  render_kew(tree, rank, tip_groups, mark, prefix, selected, context, taxa,
             projected[projected$status == "placed", ])
  summaries <- c(summaries, sprintf("- %s · %d tips%s", rank, length(tips), if (context) " (selected order in context)" else ""))
  message(tail(summaries, 1))
}
save_table(do.call(rbind, audit), "rank_events.tsv")
layers("finish")
writeLines(c("# Kew Tree of Life Explorer 4.0", "", paste("Scope:", scope), summaries, "",
             "Event placement by rank: rank_events.tsv. See event_mapping.tsv for references.",
             sprintf("%d angiosperm samples in scope, %d representatives, %d other samples removed.",
                     length(in_scope), nrow(taxa), length(in_scope) - nrow(taxa)),
             sprintf("%d representatives labelled sp. by genus only.", sum(grepl(" sp\\.$", taxa$species))),
             "One tip per binomial, preferring the unranked name then the first original label in byte order.",
             "See samples.tsv for all IDs, original labels, the ERR7619721 name refinement and exclusions.",
             "Independent official order, family and species trees pruned by taxon. Gymnosperm outgroups removed.",
             "Nuclear evidence: Angiosperms353, weighted ASTRAL. All 353 loci marked In_tree=Y for this release.",
             "Per-sample locus recovery varies. DNA barcoding was used for specimen validation.",
             "No chloroplast, mitochondrial or combined-genome topology imported.",
             "Apodanthaceae is labelled Malpighiales on the family tree and Cucurbitales on the species tree.",
             "Filtering and colours use the species-tree assignment. The original family topology is retained.",
             "Topology only. Branch lengths are graphical. Source supports are omitted after pruning.",
             "Highlights indicate selected orders or exact project species names only, not specimen identity.",
             "Royal Botanic Gardens, Kew (April 2026). Kew Tree of Life Explorer release 4.0. CC BY 4.0.",
             base_url, "https://creativecommons.org/licenses/by/4.0/", "https://treeoflife.kew.org/methods",
             "https://doi.org/10.1038/s41586-024-07324-0", "https://doi.org/10.1093/sysbio/syab035"),
           file.path(stage, "review.md"))
if (file.exists(output) || !file.rename(stage, output)) stop("Could not publish results from ", stage)
