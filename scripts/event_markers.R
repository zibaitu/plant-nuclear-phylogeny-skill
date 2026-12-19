# Multiplication describes the event. Evidence type and present-day ploidy are separate.
event_key <- c("3" = "WGT ×3", "2" = "WGD ×2", "5" = "WGDE ×5")
event_color <- c("3" = "#764581", "2" = "#176A74", "5" = "#B65134", "Meso-8x" = "#5B4383")

event_legend <- function(factors) {
  extra <- setdiff(unique(factors[!is.na(factors)]), names(event_key))
  numeric_keys <- extra[extra != "Meso-8x"]
  extra <- c(numeric_keys[order(nchar(numeric_keys), numeric_keys)], intersect("Meso-8x", extra))
  extra_labels <- ifelse(extra == "Meso-8x", "Ancient octoploidy (Meso-8x)", paste0("×", extra))
  c(event_key, setNames(as.character(extra_labels), extra))
}

event_factor <- function(event, explicit = NULL, type = event, history = NULL) {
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
  if (!is.null(history)) {
    supplied <- !is.na(history) & nzchar(trimws(history))
    stopifnot("polyploidy_history must be Meso-8x" = all(trimws(history[supplied]) == "Meso-8x"),
              "Use a multiplication factor or a polyploidy history for each event" =
                is.null(explicit) || all(is.na(explicit[supplied]) | !nzchar(trimws(explicit[supplied]))))
    factor[supplied] <- "Meso-8x"
  }
  factor
}

event_badge <- function(factor) !factor %in% names(event_color)
event_tone <- function(factor) if (event_badge(factor)) "#41586B" else event_color[[factor]]
event_badge_width <- function(factor) max(1.05, nchar(factor) * 0.61 + 0.35)

event_outline <- function(factor) {
  sides <- c("3" = 6, "2" = 4, "5" = 32, "Meso-8x" = 3)[[factor]]
  angle <- 2 * pi * (seq_len(sides) - 1) / sides
  if (factor == "2") angle <- angle + pi / 4
  if (factor == "Meso-8x") angle <- angle + pi / 2
  cbind(cos(angle), sin(angle))
}

event_fill <- function(factor) if (factor %in% c("5", "Meso-8x")) event_tone(factor) else "white"

event_mark_layers <- function(x, y, factor, radius = 1.05, stroke = 0.65) {
  lapply(which(!is.na(factor)), function(i) {
    key <- factor[i]
    tone <- event_tone(key)
    if (event_badge(key)) {
      mark <- grid::grobTree(
        grid::rectGrob(width = grid::unit(2 * event_badge_width(key), "mm"),
                       height = grid::unit(2.5, "mm"),
                       gp = grid::gpar(col = tone, fill = "white", lwd = stroke)),
        grid::textGrob(key, gp = grid::gpar(col = tone, fontsize = 6, fontfamily = "Arial")))
    } else {
      outline <- event_outline(key)
      mark <- grid::polygonGrob(
        x = grid::unit(0.5, "npc") + grid::unit(radius * outline[, 1], "mm"),
        y = grid::unit(0.5, "npc") + grid::unit(radius * outline[, 2], "mm"),
        gp = grid::gpar(col = tone, fill = event_fill(key), lwd = stroke, linejoin = "round"))
    }
    ggplot2::annotation_custom(mark, xmin = x[i], xmax = x[i], ymin = y[i], ymax = y[i])
  })
}
