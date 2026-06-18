beta_ab_test <- function(control_n, control_x, treatment_n, treatment_x,
                         prior_alpha = 1, prior_beta = 1, draws = 200000, seed = 42) {
  set.seed(seed)
  control_post <- rbeta(draws, prior_alpha + control_x, prior_beta + control_n - control_x)
  treatment_post <- rbeta(draws, prior_alpha + treatment_x, prior_beta + treatment_n - treatment_x)

  lift <- treatment_post - control_post
  prob_treatment_better <- mean(treatment_post > control_post)
  expected_loss_treatment <- mean(pmax(control_post - treatment_post, 0))
  credible_interval <- unname(quantile(lift, c(0.025, 0.975)))

  decision <- if (prob_treatment_better > 0.95) {
    "promote_treatment"
  } else if (prob_treatment_better < 0.05) {
    "keep_control"
  } else {
    "continue"
  }

  list(
    prob_treatment_better = prob_treatment_better,
    expected_lift = mean(lift),
    credible_interval = credible_interval,
    expected_loss_choosing_treatment = expected_loss_treatment,
    decision = decision
  )
}

if (sys.nframe() == 0) {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) >= 4) {
    result <- beta_ab_test(as.numeric(args[1]), as.numeric(args[2]), as.numeric(args[3]), as.numeric(args[4]))
    cat(sprintf("P(treatment > control) = %.4f\n", result$prob_treatment_better))
    cat(sprintf("expected lift          = %.5f\n", result$expected_lift))
    cat(sprintf("95%% credible interval  = [%.5f, %.5f]\n", result$credible_interval[1], result$credible_interval[2]))
    cat(sprintf("decision               = %s\n", result$decision))
  }
}
