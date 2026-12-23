# Robustness check: logistic mixed model with speaker and conversation intercepts.
# Usage: Rscript glmm.R counts.csv out.csv
# counts.csv has one row per speaker and type: speaker, conversation, group, type, n, missed
suppressPackageStartupMessages(library(lme4))
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1], stringsAsFactors = FALSE)
d <- d[d$n > 0, ]
d$group <- factor(d$group, levels = c("N1", "N2", "L2"))
d$type <- factor(d$type, levels = c("um", "uh"))
contrasts(d$type) <- contr.sum(2)  # group effects are then averages over the two types
fit <- glmer(cbind(missed, n - missed) ~ group * type + (1 | conversation) + (1 | speaker),
             data = d, family = binomial, control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5)))
s <- coef(summary(fit))
messages <- fit@optinfo$conv$lme4$messages  # also mentions singular fits, reported separately
terms <- c("groupL2", "groupN2")
out <- data.frame(term = terms, log_odds_ratio = s[terms, 1], se = s[terms, 2], p = s[terms, 4],
                  converged = !any(grepl("converge", messages)), singular = isSingular(fit),
                  sd_speaker = attr(VarCorr(fit)$speaker, "stddev"),
                  sd_conversation = attr(VarCorr(fit)$conversation, "stddev"))
write.csv(out, args[2], row.names = FALSE)
