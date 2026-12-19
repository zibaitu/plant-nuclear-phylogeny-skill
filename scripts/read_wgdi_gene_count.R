# Count distinct genes at the anchors of the archived self-comparison blocks.
read_wgdi_syntenic_gene_count <- function(block_file) {
    if (is.na(block_file)) return(NA_integer_)
    run_dir <- dirname(block_file)
    config <- file.path(run_dir, c("total.conf", "建库与配置/total.conf"))
    config <- config[file.exists(config)][1L]
    stopifnot(file.exists(block_file), !is.na(config))

    config_lines <- trimws(readLines(config, encoding = "UTF-8", warn = FALSE))
    sections <- grep("^\\[.*\\]$", config_lines)
    blockinfo <- match("[blockinfo]", config_lines[sections])
    stopifnot(!is.na(blockinfo))
    end <- c(sections, length(config_lines) + 1L)[blockinfo + 1L]
    settings <- config_lines[seq.int(sections[blockinfo] + 1L, end - 1L)]
    field <- function(key) {
        prefix <- paste0("^", key, "\\s*=\\s*")
        value <- sub(prefix, "", grep(prefix, settings, value = TRUE))
        stopifnot(length(value) == 1L, nzchar(value))
        value
    }
    gff_name <- field("gff1")
    lens_name <- field("lens1")
    stopifnot(field("gff2") == gff_name, field("lens2") == lens_name,
              field("savefile") == basename(block_file))
    input_dirs <- c(run_dir, dirname(run_dir))
    input_dir <- input_dirs[file.exists(file.path(input_dirs, gff_name)) &
                            file.exists(file.path(input_dirs, lens_name))][1L]
    stopifnot(!is.na(input_dir))
    read_input <- function(name) read.delim(file.path(input_dir, name), header = FALSE,
                                          colClasses = "character", quote = "", comment.char = "",
                                          fileEncoding = "UTF-8-BOM")
    gff <- read_input(gff_name)
    lens <- read_input(lens_name)
    chromosome <- match(gff[[1L]], lens[[1L]])
    genes <- gff[[2L]][!is.na(chromosome)]
    observed <- tabulate(chromosome, nbins = nrow(lens))
    stopifnot(length(genes) > 0L, !anyDuplicated(genes), all(nzchar(genes)),
              !anyDuplicated(lens[[1L]]), all(observed == as.integer(lens[[3L]])))

    # WGDI stores chromosome-local gene order in block1/block2.
    gene_keys <- paste(gff[[1L]][!is.na(chromosome)], gff[[6L]][!is.na(chromosome)], sep = ":")
    stopifnot(!anyDuplicated(gene_keys))
    blocks <- read.csv(block_file, colClasses = "character", check.names = FALSE)
    side1 <- strsplit(blocks$block1, "_", fixed = TRUE)
    side2 <- strsplit(blocks$block2, "_", fixed = TRUE)
    block_lengths <- as.integer(blocks$length)
    stopifnot(all(lengths(side1) == block_lengths), all(lengths(side2) == block_lengths))
    keys1 <- paste(rep(blocks$chr1, block_lengths), unlist(side1, use.names = FALSE), sep = ":")
    keys2 <- paste(rep(blocks$chr2, block_lengths), unlist(side2, use.names = FALSE), sep = ":")
    matches <- match(unique(c(keys1, keys2)), gene_keys)
    stopifnot(!anyNA(matches))
    length(unique(genes[matches]))
}
