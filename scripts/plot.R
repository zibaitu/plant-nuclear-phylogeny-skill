a=commandArgs(TRUE)
if (length(a) < 3 || a[3] != "project") stop("Use plot.R for project trees and kew.R for Kew trees.")
# Invalidate prior results before any input or dependency check.
managed <- !("--draft" %in% a || ("--example" %in% a && a[2]=="Demo" && !"--audit-only" %in% a))
result_dir <- normalizePath(a[1],mustWork=TRUE)
manifest <- file.path(result_dir,"project_render.tsv")
queue_file <- file.path(result_dir,"work_queue.tsv")
if (managed) {
  writeLines("pending",manifest)
  writeLines("event_id\tevent\treference\tstatus\treason",file.path(result_dir,"event_audit.tsv"))
  writeLines(c("stage\tkind\tkey\ttask\tscope","6\taudit\tinput\tAudit interrupted or invalid input. Check R diagnostic.\ttree"),queue_file)
}
record_render <- function(prefix) {
  if (!managed) return(invisible(NULL))
  inputs <- c("tree.nwk","species.tsv","events.tsv","papers.tsv","coverage.tsv","evidence.tsv",
              "reading.tsv","figures.tsv","searches.tsv","nodes.tsv","conflicts.tsv",
              "replacements.tsv","tentative.txt","audit_mode.txt","event_audit.tsv")
  files <- c(inputs,paste0(prefix,c(".pdf",".svg")))
  hashes <- unname(tools::md5sum(file.path(result_dir,files)))
  stopifnot(!anyNA(tail(hashes,2)))
  writeLines(paste(files,ifelse(is.na(hashes),"-",hashes),sep="\t"),manifest)
}
library(ape)
script_path <- sub("^--file=", "", grep("^--file=", commandArgs(), value=TRUE)[1])
source(file.path(dirname(normalizePath(script_path)), "event_markers.R"), encoding="UTF-8")
readtab=function(f) read.delim(file.path(a[1],f),colClasses="character",quote="",na.strings=NULL,fileEncoding="UTF-8-BOM")
s=readtab("species.tsv"); e=readtab("events.tsv")
t=read.tree(file.path(a[1],"tree.nwk"))
id=sub("_.*","",t$tip.label); n=length(id); k=nrow(e)
stopifnot(n>=2,!anyDuplicated(id),!anyDuplicated(s$id),setequal(id,s$id),!anyDuplicated(e$event_id),all(nzchar(s$group)),all(nzchar(s$scientific_name)))
s=s[match(id,s$id),]
for(v in c(s$syntenic_blocks,s$syntenic_genes))stopifnot(grepl("^([0-9]+|—)$",v))
parid=integer(n+t$Nnode);parid[t$edge[,2]]=t$edge[,1]
kids=function(i)t$edge[t$edge[,1]==i,2]
desc=function(i)if(i<=n)i else unlist(lapply(kids(i),desc))
root=n+1
anchor=function(v){
 if(v=="@root")return(root)
 z=trimws(strsplit(v,",")[[1]])
 m=match(z,id);stopifnot(!anyNA(m),!anyDuplicated(m))
 b=if(length(m)==1)m else getMRCA(t,m)
 if(!setequal(desc(b),m))stop("Non-clade: ",v)
 b
}
b=vapply(e$descendant_ids,function(v) tryCatch(anchor(v),error=function(err) NA_real_),numeric(1))
for (h in unique(b[duplicated(b) & !is.na(b)])) {
 ii=which(b==h)
 seqs=e$sequence[ii]
 ids=unique(e$series[ii])
 reviewed=length(ids)==1 && nzchar(trimws(ids)) && length(seqs)==length(ii) &&
   (all(seqs=="?") || (all(grepl("^[1-9][0-9]*$",seqs)) && !anyDuplicated(seqs)))
 if(!reviewed) b[ii]=NA_real_
}
tent=file.path(a[1],"tentative.txt")
u=if(file.exists(tent))sapply(readLines(tent),anchor) else integer()
ev=c("Nuclear tree + Ks","Nuclear-tree evidence","Synteny + Ks","Comparative genomics")
ec=c("#8B315F","#3D5695","#E08214","#1E7269")
typ=match(e$evidence,ev)
for(i in which(is.na(typ))){
 h=tolower(e$evidence[i])
 typ[i]=if(grepl("nuclear gene",h))if(grepl("ks",h))1 else 2 else if(grepl("synteny",h))if(grepl("ks",h))3 else 4 else NA_integer_
}
stopifnot(grepl("^[A-Za-z][A-Za-z0-9_-]*$",a[2]))
# Only audited inputs can use the publication filename.
audit = function(deferred_events=character(),deferred_papers=character()) {
  papers = readtab("papers.tsv")
  coverage = readtab("coverage.tsv")
  evidence = readtab("evidence.tsv")
  papers = papers[!papers$id %in% deferred_papers,,drop=FALSE]
  evidence = evidence[!evidence$key %in% deferred_events,,drop=FALSE]
  replaced = papers$id[papers$status=="replaced"]
  if (length(replaced)) {
    alternatives = readtab("replacements.tsv")
    required = c("original","question","refs","outcome","reason")
    stopifnot(all(required %in% names(alternatives)),all(replaced %in% alternatives$original))
    resolved = alternatives[alternatives$original %in% replaced,required,drop=FALSE]
    stopifnot(all(resolved$outcome=="full"), all(nzchar(trimws(as.matrix(resolved)))))
    for (refs in resolved$refs) {
      sources = trimws(strsplit(refs,",")[[1]])
      stopifnot(length(sources)>0, all(sources %in% papers$id[papers$status=="reviewed"]))
    }
  }
  if (any(papers$status=="pending")) message("Pending papers: ",paste(papers$id[papers$status=="pending"],collapse=", "))
  if (any(coverage$status!="direct")) message("Missing direct evidence: ",paste(coverage$id[coverage$status!="direct"],collapse=", "))
  stopifnot(all(c("id","status","source","notes") %in% names(papers)),
            nrow(papers)>0, !anyDuplicated(papers$id),
            all(papers$status %in% c("reviewed","excluded","replaced")),
            all(nzchar(papers$notes)), all(nzchar(papers$source)),
            all(c("id","status","refs","search") %in% names(coverage)),
            setequal(coverage$id,id), !anyDuplicated(coverage$id),
            all(coverage$status=="direct"), all(nzchar(coverage$search)),
            all(c("key","refs","figure","decision") %in% names(evidence)),
            all(nzchar(evidence$figure)), all(nzchar(evidence$decision)))
  keys = vapply(root:length(parid), function(i) paste(sort(id[desc(i)]),collapse=","), character(1))
  stopifnot(all(c(keys,setdiff(e$event_id,deferred_events)) %in% evidence$key))
  for (ref in c(coverage$refs,evidence$refs)) {
    stopifnot(nzchar(ref),all(trimws(strsplit(ref,",")[[1]]) %in% papers$id[papers$status=="reviewed"]))
  }
  stopifnot(!length(u))
}
draft = "--draft" %in% a
audit_only <- "--audit-only" %in% a
if (draft && audit_only) stop("Audit-only cannot render a draft")
demo <- "--example" %in% a && a[2]=="Demo" && !audit_only
split_output <- FALSE
if (!demo) {
  source(file.path(dirname(normalizePath(script_path)), "review.R"),encoding="UTF-8")
  mode_file <- file.path(a[1],"audit_mode.txt")
  mode_arg <- grep("^--audit-mode=",a,value=TRUE)
  mode <- if (length(mode_arg)) sub("^--audit-mode=","",mode_arg) else
    if (file.exists(mode_file)) trimws(readLines(mode_file,encoding="UTF-8")) else character()
  stopifnot(length(mode)<=1L, all(mode %in% c("joint","split")))
  result <- review_literature()
  if (result$tree_ready) {
    tryCatch(audit(result$pending,result$deferred_papers),error=function(err) {
      msg <- gsub("[\r\n\t]+"," ",conditionMessage(err))
      cat("6\taudit\tevidence\t",msg,"\ttree\n",sep="",file=queue_file,append=TRUE)
      cat("audit\tevidence\t",msg,"\ttree\n",sep="",file=file.path(result_dir,"audit_gaps.tsv"),append=TRUE)
      stop(err)
    })
  }
  if (length(mode_arg)) writeLines(mode,mode_file)
  if (!result$full_ready && !(draft && "--preview-only" %in% a)) {
    if (!result$tree_ready)
      stop("Tree audit blocked. See work_queue.tsv.")
    if (!length(mode) && length(result$pending))
      stop("AUDIT_MODE_REQUIRED. Tree passed. Await user choice: --audit-mode=joint or --audit-mode=split. See event_audit.tsv.")
    if (!identical(mode,"split") || !length(result$pending))
      stop("Joint audit pending. See event_audit.tsv and work_queue.tsv.")
    keep <- !e$event_id %in% result$pending
    e <- e[keep,,drop=FALSE]
    b <- b[keep]
    typ <- typ[keep]
    k <- nrow(e)
    split_output <- TRUE
    message("Tree audit passed. Rendering verified events. Pending: ",paste(result$pending,collapse=", "))
  }
  if (audit_only) quit(save="no")
}
if (anyNA(b)) stop("Check clade or shared-branch series for ", paste(e$event_id[is.na(b)], collapse=", "))
stopifnot(!anyNA(typ), all(nzchar(e$reference)))
factors <- event_factor(e$event, e[["multiplication_factor"]],
                        history=e[["polyploidy_history"]])
legend_entries <- event_legend(factors)
legend_rows <- ceiling(length(legend_entries)/4)
p=s$ploidy_display
pc=ifelse(p=="—",6,ifelse(grepl("ALLO",p),1,ifelse(grepl("Variable|/",p),3,ifelse(grepl("Hybrid",p),4,ifelse(grepl("Meso",p),5,2)))))
fills=c("#A9CCEE","#A9D6C2","#F3CF9A","#E8B9D2","#D4C4E8","#F1F4F6")
pl=c("Allopolyploid","Reported ploidy / 2n","Variable cytotype","Hybrid accession","Ancient octoploidy","No annotation")
pal=c("#0072B2","#E69F00","#009E73","#CC79A7","#56B4E9","#D55E00","#7B5EA7","#F0E442","#332288","#999999")
depth=function(i)if(i==root)0 else 1+depth(parid[i])
d=sapply(seq_along(parid),depth)
step=max(12,if(n<15)104/max(d) else 94/max(d)); gw=max(34,max(nchar(s$group))*1.9)
many=max(1,table(b))
slot=if(many>1) max(12,6+max(nchar(e$event_id))*1.7) else 0
step=max(step,many*slot)
x=gw+max(14,1+many*slot)+d*step;x[1:n]=max(x)+3
nm=max(x)+2
measure_label_widths <- function() {
  path <- tempfile(fileext=".svg")
  svglite::svglite(path, pointsize=12)
  on.exit({ dev.off(); unlink(path) })
  par(family="Arial")
  name_width <- strwidth(s$scientific_name, units="inches", cex=7/12, font=3)*25.4
  id_width <- strwidth(id, units="inches", cex=6.2/12, font=2)*25.4
  max(name_width+id_width)
}
# The IDs are right-aligned at tab+10. Keep at least 4 mm clear in every row.
tab=nm+measure_label_widths()+4-10
W=max(245,tab+109)
dy=if(n<15)7 else 3.8
if(many>1){
 dy=max(dy,8*many)
 for(i in which(duplicated(b)|duplicated(b,fromLast=TRUE))){
   e$event[i]=paste(e$event[i],if(e$sequence[i]=="?") "(order unresolved)" else paste("(older to younger, position",e$sequence[i],")"))
 }
}
y=31+(0:(n-1))*dy
for(i in root:length(parid))y[i]=mean(range(y[desc(i)]))
# Internal branches meet the midpoint of the immediate children.
for(i in order(d,decreasing=TRUE))if(i>n)y[i]=mean(range(y[kids(i)]))
bottom=max(y)+6
lines=unlist(lapply(seq_len(k),function(i)strwrap(paste(e$event_id[i],e$event[i],if(nzchar(e$literature_ks[i]))paste(" | Ks",e$literature_ks[i])," | ",e$reference[i]),width=floor(W/1.6))))
H=bottom+42+4*length(lines)+6*(legend_rows-1)
ink="#1F2F40";rule="#C9D6E0"
if(.Platform$OS.type=="windows")windowsFonts(Arial=windowsFont("Arial"))
draw=function(){
 par(mar=rep(0,4),xaxs="i",yaxs="i",family="Arial")
 plot.new();plot.window(c(0,W),c(H,0))
 tx=function(x,y,z,size=6.2,font=1,adj=0,col=ink)text(x,y,z,cex=size/12,font=font,adj=c(adj,.5),col=col)
 ln=function(y)segments(5,y,W-5,y,col=rule,lwd=.25*96/25.4)
 tx(5,6,a[2],16,2);tx(5,14,"Nuclear phylogeny  /  Literature synthesis",8.5)
 ln(26);ln(bottom)
 g=rle(s$group);end=cumsum(g$lengths)
 for(j in seq_along(end)){
 lo=end[j]-g$lengths[j]+1;hi=end[j]
 rect(gw-2,y[lo]-dy/2,gw,y[hi]+dy/2,col=pal[(j-1)%%10+1],border=NA)
 tx(gw-4,mean(y[c(lo,hi)]),g$values[j],6.5,2,1)
 if(j>1)ln(y[lo]-dy/2)
 }
 branch=function(...)segments(...,col="#516679",lwd=.4*96/25.4,lend="round")

 left=rep(gw+1,length(x));left[-root]=x[parid[-root]]
 branch(left,y,x,y)
 for(i in root:length(x)){
 z=range(y[kids(i)]);branch(x[i],z[1],x[i],z[2])
 if(length(kids(i))>2)points(x[i],y[i],pch=21,bg="white",col="#516679",cex=.65)
 }
 if(length(u))points(x[u],y[u],pch=5,col="#98652E",cex=.8)
 mark=function(xx,yy,factor){
  if (is.na(factor)) return(invisible(NULL))
  tone <- event_tone(factor)
  if (event_badge(factor)) {
   w <- event_badge_width(factor)
   rect(xx-w,yy-1.25,xx+w,yy+1.25,border=tone,col="white",lwd=1)
   tx(xx,yy,factor,6,adj=.5,col=tone)
  } else {
   outline <- event_outline(factor)
   polygon(xx + 1.05 * outline[,1], yy - 1.05 * outline[,2],
           border=tone, col=event_fill(factor), lwd=1)
  }
 }
 for(i in seq_len(k)){
 h=b[i]
 key <- factors[i]
 badge_width <- if(!is.na(key) && event_badge(key)) event_badge_width(key) else 0
 xx=left[h]+max(1.8,badge_width+.35)
 peers=which(b==h)
 yy_event=y[h]
 if(length(peers)>1){
  if(e$sequence[i]=="?"){
   yy_event=y[h]+4*(match(i,peers)-(length(peers)+1)/2)
   branch(xx,y[h],xx,yy_event)
  } else xx=xx+slot*sum(as.numeric(e$sequence[peers])<as.numeric(e$sequence[i]))
 }
 lab=e$event_id[i]
 ks=e$literature_ks[i]
 if(nzchar(ks) && length(peers)==1){
  full=paste(lab,"· Ks",ks)
  if(strwidth(full,cex=6.2/12,font=2)+5<x[h]-left[h]) lab=full
 }
 mark(xx,yy_event,key);tx(xx+max(2,badge_width+.7),yy_event-1.32,lab,6.2,2,col=ec[typ[i]])
 }
 tx(nm,y[1:n],s$scientific_name,7,3)
 tx(tab+46,18,"WGDI self-comparison",7.2,2,.5)
 count=function(v)ifelse(v=="—","—",format(as.numeric(replace(v,v=="—",NA)),big.mark=",",scientific=FALSE,trim=TRUE))
 blocks=as.numeric(replace(s$syntenic_blocks,s$syntenic_blocks=="—",NA))
 yy=y[seq_len(n)]
 rect(tab+12,yy-1.48,tab+77,yy+1.48,col=rep(c("#F4F8FA","#FFFFFF"),length.out=n),border=NA)
 segments(tab+14,yy,tab+14+17*blocks/max(1,blocks,na.rm=TRUE),yy,col="#3D7E8E",lwd=.52*96/25.4,lend="round")
 for(j in 1:4){
 xx=tab+c(10,48,72,89)[j]
 tx(xx,23,c("ID","Syntenic blocks","Syntenic genes","Ploidy / 2n")[j],6.5,2,if(j==4).5 else 1)
 if(j==4)rect(xx-12,y[1:n]-1.48,xx+12,y[1:n]+1.48,col=fills[pc],border=NA)
 tx(xx,y[1:n],list(id,count(s$syntenic_blocks),count(s$syntenic_genes),p)[[j]],6.2,if(j==1)2 else 1,if(j==4).5 else 1)
 }
 yy=bottom+5
 tx(5,yy,"Polyploidy events",6.5,2)
 columns <- min(4,length(legend_entries))
 for(i in seq_along(legend_entries)){
  xx=34+((i-1)%%columns)*(W-35)/columns
  row_y=yy+6*((i-1)%/%columns)
  key <- names(legend_entries)[i]
  mark(xx,row_y,key)
  tx(xx+if(event_badge(key)) event_badge_width(key)+1.5 else 3,row_y,legend_entries[i])
 }
 yy=yy+6*legend_rows
 tx(5,yy,"Ploidy / origin",6.5,2)
 for(i in seq_along(pl)){
  xx=34+(i-1)*(W-35)/length(pl)
  rect(xx-2,yy-1.3,xx+2,yy+1.3,col=fills[i],border=NA)
  tx(xx+3,yy,pl[i])
 }
 yy=yy+6
 ln(yy-2)
 if(length(lines)){
  event_lines=yy+2+4*(seq_along(lines)-1)
  starts=grep("^E[0-9]+ ",lines)
  line_x <- rep(9,length(lines))
  if(length(starts)==k)for(i in seq_len(k)){
   key <- factors[i]
   mark(6,event_lines[starts[i]],key)
   if(!is.na(key) && event_badge(key)){
    last <- if(i==k) length(lines) else starts[i+1]-1
    line_x[starts[i]:last] <- max(9,7.5+event_badge_width(key))
   }
  }
  tx(line_x,event_lines,lines)
 }
 yy=yy+4*length(lines)+4;ln(yy)
 points(6,yy+3,pch=21,bg="white",col="#516679",cex=.65)
 tx(9,yy+3,"Unresolved split")
 points(47,yy+3,pch=5,col="#98652E",cex=.8)
 tx(50,yy+3,"Provisional split")
 tx(5,yy+8,"Branch lengths are schematic.")
 tx(5,yy+12,"Syntenic genes count unique anchors.   —  unavailable.   *  literature cytotype.")
 dev.off()
}
if (!split_output && !draft && !"--audit-only" %in% a) source(file.path(dirname(normalizePath(sub("^--file=","",grep("^--file=",commandArgs(),value=TRUE)[1]))),"route.R"),encoding="UTF-8")
output_order <- if (draft) paste0(a[2],"_DRAFT") else
  if (split_output) paste0(a[2],"_CONFIRMED_EVENTS") else a[2]
out=file.path(a[1],paste0(output_order,"_",a[3]))
cairo_pdf(paste0(out,".pdf"),width=W/25.4,height=H/25.4,pointsize=12);draw()
svglite::svglite(paste0(out,".svg"),width=W/25.4,height=H/25.4,pointsize=12);draw()
record_render(basename(out))
cat(n,k,"tips/events\n")
