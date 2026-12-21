# Optional offline rebuild. Run from the skill root with the original Kew tree and Zenodo Trees.zip.
library(ape)
args <- commandArgs(TRUE)
stopifnot(length(args) == 2,
          digest::digest(file=args[1], algo="sha256") == "ff2cdf88a6f46da1f4155b36a4d9a96a838d415f9d609b8c8a284019f6e11b20",
          digest::digest(file=args[2], algo="sha256") == "a13734f0549661ee4a1273b3ef61b4326da29789d3b3ce7b1723f362dee65f66")
base <- "database/kew/base.zip"
view <- jsonlite::fromJSON(readLines(unz(base, "species.json"), warn=FALSE))
samples <- read.delim(unz(base, "samples.tsv"), quote="", colClasses="character")
tips <- samples[samples$status=="retained",]
n <- length(view$names)
stopifnot(identical(tips$species, view$names), n==20375)
edges <- cbind(view$parent, view$child)+1L

# Label a split by its two sets of shared tips, on the Kew leaf order.
# Each set must be a contiguous interval: a missing interior tip invalidates the match.
splits <- function(edge, ranks) {
  size <- max(edge)
  left <- right <- integer(size)
  for (i in seq_len(nrow(edge))) {
    p <- edge[i,1]
    if (left[p]==0L) left[p] <- edge[i,2] else {
      stopifnot(!right[p])
      right[p] <- edge[i,2]
    }
  }
  lo <- rep(Inf,size)
  hi <- k <- numeric(size)
  ix <- which(!is.na(ranks))
  lo[ix] <- hi[ix] <- ranks[ix]
  k[ix] <- 1
  for (i in rev(seq_len(nrow(edge)))) {
    p <- edge[i,1]
    c <- edge[i,2]
    lo[p] <- min(lo[p],lo[c])
    hi[p] <- max(hi[p],hi[c])
    k[p] <- k[p]+k[c]
  }
  nodes <- which(left>0)
  a <- left[nodes]
  b <- right[nodes]
  valid <- k[a]>0 & k[b]>0 & hi[a]-lo[a]+1==k[a] & hi[b]-lo[b]+1==k[b] &
           hi[nodes]-lo[nodes]+1==k[nodes]
  key <- paste(lo[nodes],pmax(lo[a],lo[b]),hi[nodes],sep="/")
  stopifnot(!anyDuplicated(key[valid]))
  data.frame(node=nodes[valid], key=key[valid], count=k[nodes[valid]])
}
raw <- read.tree(args[1])
original <- splits(raw$edge, match(raw$tip.label,tips$original))
full <- splits(edges,seq_len(n))
index <- original$node[match(full$key,original$key)]
stopifnot(!anyNA(index), identical(full$node,seq.int(n+1L,2L*n-1L)))
lpp <- as.numeric(raw$node.label[index-Ntip(raw)])
stopifnot(all(is.na(lpp) | (lpp>=0 & lpp<=1)))

# Estimate neither new dates nor intervals. Read the two published chronograms.
dated <- function(model) {
  name <- paste0("Trees/4_",model,"_tree_smoothing_10_pruned_for_diversification_analyses.tre")
  t <- read.tree(text=readLines(unz(args[2],name),warn=FALSE))
  labels <- paste(tips$order,tips$family,gsub(" ","_",tips$species),sep="_")
  use <- labels %in% t$tip.label & !endsWith(labels,"_sp.")
  shared <- labels[use]
  stopifnot(!anyDuplicated(t$tip.label), !anyDuplicated(shared))
  source <- splits(t$edge,match(t$tip.label,shared))
  target <- splits(edges,match(labels,shared))
  idx <- match(target$key,source$key)
  found <- which(!is.na(idx))
  height <- node.depth.edgelength(t)
  crown <- height[seq_len(Ntip(t))]
  stopifnot(diff(range(crown))<0.001)
  age <- mean(crown)-height[source$node[idx[found]]]
  stopifnot(all(age>0))
  list(nodes=data.frame(node=target$node[found]-1L, age=round(age,2), overlap=target$count[found]),
       sampled=which(use)-1L)
}
young <- dated("young")
old <- dated("old")
sampled <- young$sampled
stopifnot(identical(sampled,old$sampled))
young <- young$nodes
old <- old$nodes
stopifnot(identical(young$node,old$node),identical(young$overlap,old$overlap))
dates <- cbind(young$node,young$age,old$age,young$overlap)
data <- list(lpp=lpp, dates=dates, sampled=sampled)
jsonlite::write_json(data,"database/nodes.json",na="null",digits=8)
print(c(support=sum(!is.na(lpp)),dated=nrow(dates)))
print(head(dates))
print(head(lpp))
