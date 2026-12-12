# Multiplication describes the event. Evidence type and present-day ploidy are separate.
event_key <- c("3" = "WGT ×3", "2" = "WGD ×2", "5" = "WGDE ×5")
event_color <- c("3" = "#764581", "2" = "#176A74", "5" = "#B65134")

event_factor <- function(event, explicit = NULL, type = event) {
  patterns <- c("3" = "\\b(WGT|triplication)\\b",
                "2" = "\\b(WGD|whole[- ]genome duplication)\\b",
                "5" = "\\b(quintuplication|pentaplication)\\b|\\bWGDE\\s*[×x]\\s*5\\b")
  factor <- rep(NA_character_, length(event))
  if (length(event)) {
    description <- paste(event, type)
    matches <- do.call(cbind, lapply(patterns, grepl, x = description,
                                    ignore.case = TRUE, perl = TRUE))
    decided <- rowSums(matches) == 1L
    if (any(decided))
      factor[decided] <- names(patterns)[max.col(matches[decided, , drop = FALSE])]
  }
  if (!is.null(explicit)) {
    supplied <- !is.na(explicit) & nzchar(trimws(explicit))
    value <- trimws(explicit[supplied])
    stopifnot("multiplication_factor must be an integer of at least 2" =
                all(grepl("^(?:[2-9]|[1-9][0-9]+)$", value, perl = TRUE)))
    factor[supplied] <- value
  }
  factor
}

event_outline <- function(factor) {
  sides <- c("3" = 6, "2" = 4, "5" = 32)[[factor]]
  angle <- 2 * pi * (seq_len(sides) - 1) / sides
  if (factor == "2") angle <- angle + pi / 4
  cbind(cos(angle), sin(angle))
}

event_fill <- function(factor) if (factor == "5") event_color[[factor]] else "white"

event_mark_layers <- function(x, y, factor, radius = 1.05, stroke = 0.65) {
  lapply(which(factor %in% names(event_key)), function(i) {
    outline <- event_outline(factor[i])
    mark <- grid::polygonGrob(
      x = grid::unit(0.5, "npc") + grid::unit(radius * outline[, 1], "mm"),
      y = grid::unit(0.5, "npc") + grid::unit(radius * outline[, 2], "mm"),
      gp = grid::gpar(col = event_color[[factor[i]]], fill = event_fill(factor[i]),
                      lwd = stroke, linejoin = "round"))
    ggplot2::annotation_custom(mark, xmin = x[i], xmax = x[i], ymin = y[i], ymax = y[i])
  })
}
