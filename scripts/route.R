script=normalizePath(sub("^--file=","",grep("^--file=",commandArgs(),value=TRUE)[1]))
home=dirname(script)
template=file.path(home,"templates",a[2])
paths=file.path(a[1],c("tree.nwk","species.tsv","events.tsv","tentative.txt"))
fingerprint=unname(tools::md5sum(paths))
fingerprint[is.na(fingerprint)]="-"
if(file.exists(file.path(template,"render.R")) && identical(fingerprint,readLines(file.path(template,"inputs.txt")))){
 message("Reviewed template: ",a[2])
 out=normalizePath(a[1])
 setwd(out)
 out=paste0(a[2],"_project")
 source(file.path(template,"render.R"),encoding="UTF-8")
 record_render(paste0(a[2],"_project"))
 quit(save="no")
}
message("Adaptive layout")
