# Called after plot.R has validated the input tree and computed descendants.
review_literature <- function() {
  gaps <- data.frame(kind=character(), key=character(), task=character())
  flag <- function(kind, key, task) {
    gaps <<- rbind(gaps, data.frame(kind=kind, key=key, task=task))
  }
  table_for <- function(name, fields) {
    path <- file.path(a[1], name)
    if (!file.exists(path)) {
      writeLines(paste(fields, collapse="\t"), path, useBytes=TRUE)
    }
    data <- readtab(name)
    if (!all(fields %in% names(data))) stop(name, " missing: ", paste(setdiff(fields,names(data)),collapse=", "))
    for (field in fields) data[[field]] <- trimws(data[[field]])
    data
  }
  parts <- function(value) trimws(strsplit(value, ",", fixed=TRUE)[[1]])
  key_of <- function(ids) paste(sort(ids), collapse=",")
  complete <- function(row) nrow(row)>0 && all(nzchar(as.matrix(row)))
  papers <- readtab("papers.tsv")
  coverage <- readtab("coverage.tsv")
  evidence <- readtab("evidence.tsv")
  valid_refs <- function(value) {
    refs <- parts(value)
    length(refs)>0 && all(nzchar(refs)) && all(refs %in% reviewed)
  }
  reading <- table_for("reading.tsv", c("paper","source","methods","results","limitations","figures","supplement","decision"))
  figures <- table_for("figures.tsv", c("paper","figure","location","basis","action","reason","newick"))
  searches <- table_for("searches.tsv", c("key","round","database","date","query","result"))
  reviews <- table_for("nodes.tsv", c("key","reason","refs","decision"))
  resolutions <- table_for("conflicts.tsv", c("key","reason","refs","decision"))
  reviewed <- papers$id[papers$status=="reviewed"]
  for (paper in papers$id[papers$status=="pending"]) flag("paper",paper,"Retrieve or document replacement")
  if (!nrow(papers)) flag("paper","papers.tsv","Supply reviewed sources")
  bad <- !papers$status %in% c("pending","reviewed","excluded","replaced") |
         !nzchar(trimws(papers$source)) | !nzchar(trimws(papers$notes)) |
         !nzchar(trimws(papers$id)) | duplicated(papers$id)
  for (paper in papers$id[bad]) flag("metadata",paper,"Check unique paper ID, source, status and notes")
  replaced <- papers$id[papers$status=="replaced"]
  if (length(replaced)) {
    alternatives <- if (file.exists(file.path(a[1],"replacements.tsv")))
      table_for("replacements.tsv",c("original","question","refs","outcome","reason")) else data.frame()
    for (paper in replaced) {
      rows <- alternatives[alternatives$original==paper,,drop=FALSE]
      if (!complete(rows) || !all(rows$outcome=="full") || !all(vapply(rows$refs,valid_refs,logical(1))))
        flag("replacement",paper,"Verify full replacement, reviewed references and reasons in replacements.tsv")
    }
  }
  for (code in union(id,coverage$id)) {
    row <- coverage[coverage$id==code,,drop=FALSE]
    if (!code %in% id || nrow(row)!=1L || row$status!="direct" ||
        !nzchar(trimws(row$search)) || !valid_refs(row$refs))
      flag("coverage",code,"Verify unique direct nuclear sampling, search and reviewed references")
  }
  for (paper in reviewed) {
    row <- reading[reading$paper==paper,,drop=FALSE]
    if (nrow(row)!=1 || !complete(row) || row$decision!="done" || row$supplement=="pending") {
      flag("reading",paper,"Review methods, results, limitations and supplements")
      next
    }
    expected <- if (row$figures=="none") character() else parts(row$figures)
    recorded <- figures$figure[figures$paper==paper]
    if (!setequal(expected,recorded) || anyDuplicated(recorded))
      flag("figure",paper,"Reconcile figure inventory with reading record")
  }
  clades <- function(tree) {
    children <- split(tree$edge[,2],tree$edge[,1])
    leaves <- function(i) {
      if (i<=length(tree$tip.label)) return(tree$tip.label[i])
      unlist(lapply(children[[as.character(i)]], leaves),use.names=FALSE)
    }
    lapply(as.integer(names(children)),leaves)
  }
  sources <- list()
  for (j in seq_len(nrow(figures))) {
    row <- figures[j,]
    label <- paste(row$paper,row$figure,sep="/")
    if (!complete(row[,1:6]) || !row$action %in% c("tree","exclude","event") || !row$paper %in% papers$id) {
      flag("figure",label,"Check figure and record decision")
      next
    }
    if (row$action=="exclude") next
    if (row$basis!="nuclear" || !row$paper %in% reviewed) {
      flag("figure",label,"Require reviewed nuclear source")
      next
    }
    if (row$action=="event") next
    tree <- tryCatch(read.tree(text=row$newick),error=function(e) NULL)
    if (!inherits(tree,"phylo") || anyDuplicated(tree$tip.label) ||
        !all(tree$tip.label %in% id) || length(tree$tip.label)<2) {
      flag("tree",label,"Provide rooted source subtree using project IDs")
      next
    }
    sources[[label]] <- tree
  }
  # Credit a paper only after its full reading and figure inventory pass.
  invalid <- gaps$key[gaps$kind %in% c("reading","figure","tree")]
  accepted <- setdiff(reviewed,sub("/.*","",invalid))
  per_species <- lapply(id,function(code) {
    hits <- names(sources)[vapply(sources,function(z) code %in% z$tip.label,logical(1))]
    refs <- coverage$refs[coverage$id==code]
    matched <- if (length(refs)==1) intersect(sub("/.*","",hits),parts(refs)) else character()
    qualified <- intersect(matched,accepted)
    if (!length(matched)) {
      flag("sampling",code,"Match ID to a cited nuclear tree")
    } else if (!length(qualified)) {
      flag("species-reading",code,"Finish at least one directly sampled paper")
    }
    data.frame(id=code, species=s$scientific_name[match(code,s$id)],
               direct_papers=paste(matched,collapse=","),
               fully_read=paste(qualified,collapse=","), count=length(qualified))
  })
  summary_table <- do.call(rbind,per_species)
  write.table(summary_table,file.path(a[1],"species_reading.tsv"),sep="\t",
              quote=FALSE,row.names=FALSE,fileEncoding="UTF-8")
  message("Direct and fully reviewed: ",sum(summary_table$count>0),"/",length(id))
  project <- t
  project$tip.label <- id
  sources[["project"]] <- project
  splits <- lapply(sources,clades)
  for (pair in if(length(sources)>1) combn(names(sources),2,simplify=FALSE) else list()) {
    shared <- intersect(sources[[pair[1]]]$tip.label,sources[[pair[2]]]$tip.label)
    if (length(shared)<3) next
    for (first in splits[[pair[1]]]) for (second in splits[[pair[2]]]) {
      one <- intersect(first,shared)
      two <- intersect(second,shared)
      if (!length(intersect(one,two)) || !length(setdiff(one,two)) || !length(setdiff(two,one))) next
      key <- paste(pair[1],key_of(one),pair[2],key_of(two),sep=":")
      resolution <- resolutions[resolutions$key==key,,drop=FALSE]
      if (!complete(resolution) || !all(resolution$decision %in% c("retain","collapse")))
        flag("conflict",key,"Compare support, sampling and methods")
    }
  }
  for (target in c("order","family","genus","synonyms","citations","cited_by",id)) {
    rows <- searches[searches$key==target,,drop=FALSE]
    if (!complete(rows)) flag("search",target,"Record search source, date, query and result")
  }
  for (node in root:length(parid)) {
    if (length(kids(node))<=2 && !node %in% u) next
    key <- key_of(id[desc(node)])
    rows <- searches[searches$key==key,,drop=FALSE]
    if (!complete(rows) || length(unique(rows$database))<2 || any(rows$result=="new"))
      flag("node-search",key,"Run targeted searches in two sources and follow new leads")
    row <- reviews[reviews$key==key,,drop=FALSE]
    if (!complete(row) || !all(row$decision %in% c("polytomy","tentative")))
      flag("node",key,"Record unresolved relationship, references and decision")
    if (node %in% u) flag("tentative",key,"Resolve placement or retain draft")
  }
  for (target in unique(searches$key[tolower(searches$result)=="new"]))
    flag("search",target,"Follow new lead and record disposition")
  for (node in root:length(parid)) {
    key <- key_of(id[desc(node)])
    row <- evidence[evidence$key==key,c("key","refs","figure","decision"),drop=FALSE]
    if (!nrow(row) || !all(nzchar(trimws(as.matrix(row)))) ||
        !all(vapply(row$refs,valid_refs,logical(1))))
      flag("node-evidence",key,"Document internal node in evidence.tsv with reviewed refs, figure and decision")
  }
  event_evidence <- evidence[evidence$key %in% e$event_id,,drop=FALSE]
  refs_used <- function(refs) unique(unlist(lapply(refs,parts)))
  tree_refs <- c(coverage$refs, evidence$refs[!evidence$key %in% e$event_id],
                 figures$paper[figures$action=="tree"], reviews$refs, resolutions$refs)
  if (any(papers$status=="replaced") && file.exists(file.path(a[1],"replacements.tsv"))) {
    replacements <- readtab("replacements.tsv")
    tree_refs <- c(tree_refs,replacements$refs[replacements$original %in% papers$id[papers$status=="replaced"]])
  }
  event_only <- setdiff(refs_used(event_evidence$refs), refs_used(tree_refs))
  for (i in seq_len(nrow(e))) {
    event <- e$event_id[i]
    ev_row <- event_evidence[event_evidence$key==event,,drop=FALSE]
    if (is.na(b[i])) {
      flag("event",event,"Verify the event maps to one unique clade branch")
    }
    if (is.na(typ[i]) || !nzchar(trimws(e$reference[i]))) {
      flag("event",event,"Record event evidence category and publication reference")
    }
    refs <- refs_used(ev_row$refs)
    if (nrow(ev_row)!=1L || !complete(ev_row) || !length(refs) || !all(refs %in% accepted))
      flag("event",event,"Verify event scope, source figures, Ks and synteny against fully read papers")
  }
  gaps <- unique(gaps)
  paper_gap <- gaps$kind %in% c("paper","reading","figure")
  event_gap <- gaps$kind=="event" | (paper_gap & sub("/.*","",gaps$key) %in% event_only)
  gaps$scope <- ifelse(event_gap,"event","tree")
  pending <- unique(gaps$key[gaps$kind=="event"])
  event_audit <- e[c("event_id","event","reference")]
  event_audit$status <- ifelse(event_audit$event_id %in% pending,"pending","passed")
  event_audit$reason <- vapply(event_audit$event_id,function(event) {
    refs <- refs_used(event_evidence$refs[event_evidence$key==event])
    gaps_for_event <- (gaps$kind=="event" & gaps$key==event) |
                      (paper_gap & sub("/.*","",gaps$key) %in% refs)
    paste(unique(paste(gaps$key[gaps_for_event],gaps$task[gaps_for_event],sep=": ")),collapse=" | ")
  },character(1))
  write.table(event_audit,file.path(a[1],"event_audit.tsv"),sep="\t",quote=FALSE,row.names=FALSE,fileEncoding="UTF-8")
  stages <- c(search=1,paper=1,metadata=1,replacement=1,coverage=2,sampling=2,reading=3,figure=3,tree=3,
              "species-reading"=3,"node-search"=4,node=4,tentative=4,event=5,conflict=6,"node-evidence"=6)
  queue <- data.frame(stage=unname(stages[gaps$kind]),gaps)
  write.table(queue[order(queue$stage),],file.path(a[1],"work_queue.tsv"),
              sep="\t",quote=FALSE,row.names=FALSE,fileEncoding="UTF-8")
  write.table(gaps,file.path(a[1],"audit_gaps.tsv"),sep="\t",quote=FALSE,row.names=FALSE,fileEncoding="UTF-8")
  message("Literature audit: ",nrow(gaps)," open checks. See audit_gaps.tsv")
  list(tree_ready=!any(gaps$scope=="tree"), full_ready=nrow(gaps)==0,
       pending=pending, deferred_papers=unique(sub("/.*","",gaps$key[paper_gap & event_gap])))
}
