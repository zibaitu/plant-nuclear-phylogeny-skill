project_kew <- function(tree, events) {
  n <- length(tree$tip.label)
  size <- c(rep(1, n), numeric(tree$Nnode))
  for (i in rev(seq_len(nrow(tree$edge)))) {
    p <- tree$edge[i, 1]
    size[p] <- size[p] + size[tree$edge[i, 2]]
  }
  events$node <- rep(NA_integer_, nrow(events))
  events$status <- rep("partial_group", nrow(events))
  for (i in seq_len(nrow(events))) {
    if (!nzchar(events$targets[i])) next
    tips <- match(strsplit(events$targets[i], "|", fixed = TRUE)[[1]],
                  gsub("_", " ", tree$tip.label, fixed = TRUE))
    events$status[i] <- "outside_or_clipped"
    if (anyNA(tips)) next
    node <- if (length(tips) == 1) tips else getMRCA(tree, tips)
    events$status[i] <- "root_or_extra_tips"
    if (node == n + 1 || size[node] != length(tips)) next
    events$node[i] <- node
    events$status[i] <- "placed"
  }
  events$targets <- NULL
  events
}

render_kew <- function(tree, rank, groups, marked, prefix, selected, context, taxa, events) {
  n <- length(tree$tip.label)
  tips <- seq_len(n)
  total <- n + tree$Nnode
  edge <- tree$edge
  parent <- edge[, 1]
  child <- edge[, 2]
  children <- split(child, parent)
  names_out <- gsub("_", " ", tree$tip.label, fixed = TRUE)
  palette <- c("#176E68", "#30578B", "#AF5727", "#775590", "#508043", "#337C9D", "#9B415A")
  shade <- rep("#354E5D", total)
  shade[tips] <- rep_len(palette, length(unique(groups)))[match(groups, unique(groups))]
  height <- angle <- numeric(total)
  angle[tips] <- pi / 2 - (tips - 0.5) * (2 * pi / n)
  # Each internal junction spans its children, irrespective of their clade sizes.
  for (node in rev(unique(parent))) {
    kids <- children[[as.character(node)]]
    height[node] <- max(height[kids]) + 1
    angle[node] <- mean(range(angle[kids]))
    if (all(shade[kids] == shade[kids[1]])) shade[node] <- shade[kids[1]]
  }
  radius <- 1 - 0.85 * (height / max(height))^0.78
  px <- radius[parent] * cos(angle[child])
  py <- radius[parent] * sin(angle[child])
  x <- radius * cos(angle)
  y <- radius * sin(angle)
  # Interpolate wide angular spans so large clades have smooth circular arcs.
  arcs <- lapply(unique(parent), function(node) {
    span <- range(angle[children[[as.character(node)]]])
    theta <- seq(span[1], span[2], length.out = max(2, ceiling(diff(span) * 160)))
    cbind(radius[node] * cos(theta), radius[node] * sin(theta))
  })
  endpoints <- do.call(rbind, lapply(arcs, function(points) {
    cbind(points[-nrow(points), , drop = FALSE], points[-1, , drop = FALSE])
  }))
  arc_colors <- rep(shade[unique(parent)], vapply(arcs, nrow, integer(1)) - 1)
  dense <- n > 600
  side <- if (dense) 32 else min(44, max(12, n / 15))
  limit <- if (dense) 1.26 else if (rank == "species") 1.7 else 1.46
  title <- switch(rank, order = "Orders", family = "Families", species = "Species")
  scope <- if (context) paste("Position of", selected) else if (length(selected) == 64) "Flowering plants" else
    if (length(selected) <= 3) paste(selected, collapse = "  /  ") else paste(length(selected), "selected orders")
  subgroups <- if (length(selected) == 1 && rank == "species") "family" else "order"
  note <- if (rank == "order") "Order-level topology" else paste("Colour bands separate adjacent groups by", subgroups)
  if (any(marked)) note <- paste(note, if (context) " / Red: selected order" else " / Red: project species")
  if (dense) note <- paste(note, " / Largest sectors labelled; see the searchable species view")
  line_size <- if (dense) min(1.5, 8500 / n) else 1.25

  panel <- if (nrow(events)) 0.8 else 0
  draw <- function() {
    on.exit(dev.off())
    par(mar = rep(0, 4), xaxs = "i", yaxs = "i", family = "Arial", lend = "round")
    plot.new()
    plot.window(c(-limit, limit + panel), c(-limit, limit + 0.16), asp = 1)
    ink <- "#173C49"
    text(-limit + 0.06, limit + 0.067, paste(scope, title, sep = "    /    "),
         adj = 0, cex = side * 0.112, font = 2, col = ink)
    text(-limit + 0.06, limit - 0.017, note, adj = 0, cex = side * 0.065, col = "#425E70")
    segments(px, py, x[child], y[child], col = shade[child], lwd = line_size)
    segments(endpoints[, 1], endpoints[, 2], endpoints[, 3], endpoints[, 4],
             col = arc_colors, lwd = line_size)
    segments(1.009 * x[tips], 1.009 * y[tips], 1.034 * x[tips], 1.034 * y[tips],
             col = shade[tips], lend = "butt", lwd = min(side / 3, side * 198 / n))
    if (any(marked)) {
      highlights <- which(marked)
      points(1.02 * x[highlights], 1.02 * y[highlights], pch = 21, col = "white", bg = "#E03223",
             cex = side * 0.071, lwd = 0.8)
    }
    text(0, 0.024, format(n, big.mark = ","), cex = side * 0.105, font = 2, col = ink)
    text(0, -0.046, toupper(if (n == 1) rank else title), cex = side * 0.055, col = ink)
    if (dense) {
      runs <- rle(groups)
      positions <- cumsum(runs$lengths) - (runs$lengths - 1) / 2
      visible <- which(runs$lengths >= n / 105)
      text_angle <- pi / 2 - (positions[visible] - 0.5) * (2 * pi / n)
      labels <- runs$values[visible]
      cols <- shade[round(positions[visible])]
    } else {
      text_angle <- angle[tips]
      labels <- names_out
      cols <- ifelse(marked, "#BB2D21", ink)
    }
    for (i in seq_along(labels)) {
      a <- text_angle[i]
      left <- cos(a) < 0
      text(1.047 * cos(a), 1.047 * sin(a), labels[i], adj = c(as.numeric(left), 0.5),
           srt = a * 180 / pi + 180 * left, col = cols[i],
           font = if (rank == "species" && !dense) 3 else 1,
           cex = if (dense) 1.4 else if (n > 120) 0.8 else 0.93)
    }
    if (nrow(events)) {
      line <- min(0.105, (2 * limit - 0.55) / nrow(events))
      left <- limit + 0.045
      top <- limit - 0.14
      text(left, top, "Polyploidy events", adj = 0, font = 2, cex = side * 0.082, col = ink)
      key <- event_legend(events$factor)
      occupied <- matrix(numeric(), ncol = 2)
      for (i in seq_len(nrow(events))) {
        e <- events[i, ]
        j <- match(e$node, child)
        frac <- if (e$parallel == "1") 0.5 else (as.numeric(e$slot) + 1) / (as.numeric(e$total) + 1)
        ax <- px[j] + frac * (x[e$node] - px[j])
        ay <- py[j] + frac * (y[e$node] - py[j])
        tone <- event_tone(e$factor)
        # Offset crowded numbers with a leader to the exact branch position.
        theta <- angle[e$node] + pi / 2 + if (e$parallel == "1") as.numeric(e$slot) * pi else 0
        for (k in 0:120) {
          d <- if (k == 0 && e$parallel == "0") 0 else 0.044 + (k %/% 12) * 0.032
          bx <- ax + d * cos(theta + k * pi / 6)
          by <- ay + d * sin(theta + k * pi / 6)
          if (bx^2 + by^2 > 0.139^2 && all((occupied[,1]-bx)^2 + (occupied[,2]-by)^2 > 0.072^2)) break
        }
        occupied <- rbind(occupied, c(bx, by))
        if (d > 0) {
          segments(ax, ay, bx, by, col = "white", lwd = side * 0.17)
          segments(ax, ay, bx, by, col = tone, lwd = side * 0.08)
          points(ax, ay, pch = 16, col = tone, cex = side * 0.026)
        }
        row <- top - i * line
        points(c(bx, left + 0.03), c(by, row), pch = 21, bg = tone, col = "white",
               cex = side * 0.24, lwd = side * 0.075)
        text(c(bx, left + 0.03), c(by, row), i, col = "white", font = 2, cex = side * 0.064)
        text(left + 0.09, row, e$id, adj = 0, font = 2, col = ink, cex = side * 0.066)
        text(left + 0.405, row, key[e$factor], adj = 0, col = tone, cex = side * 0.062)
      }
      text(left, row - 0.13, "Numbers identify events.", adj = 0, cex = side * 0.052, col = ink)
      text(left, row - 0.20, "They do not indicate age.", adj = 0, cex = side * 0.052, col = ink)
    }
    text(-limit + 0.06, -limit + 0.05,
         "Royal Botanic Gardens, Kew   /   Tree of Life 4.0   /   Angiosperms353 nuclear tree   /   CC BY 4.0   /   Topology only",
         adj = 0, cex = side * 0.057, col = "#425E70")
  }
  h <- side * (1 + 0.16 / (2 * limit))
  width <- side * (1 + panel / (2 * limit))
  cairo_pdf(paste0(prefix, ".pdf"), width = width, height = h, family = "Arial")
  draw()
  svglite::svglite(paste0(prefix, ".svg"), width = width, height = h)
  draw()
  if (rank == "species") {
    view <- readLines(file.path(script_dir, "kew_view.html"), encoding = "UTF-8")
    data <- list(names = names_out, order = taxa$order, family = taxa$family, marked = which(marked) - 1L,
                 angle = angle, radius = radius, shade = shade, parent = parent - 1L, child = child - 1L)
    view[view == "/* TREE_DATA */"] <- paste0("const tree = ", jsonlite::toJSON(data, digits = 9), ";")
    writeLines(view, paste0(prefix, ".html"), useBytes = TRUE)
  }
}
