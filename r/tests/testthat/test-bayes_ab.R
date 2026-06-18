source(testthat::test_path("..", "..", "bayes_ab.R"))

test_that("treatment with a clearly higher rate is promoted", {
  result <- beta_ab_test(10000, 1200, 10000, 1400, draws = 50000, seed = 1)
  expect_gt(result$prob_treatment_better, 0.99)
  expect_equal(result$decision, "promote_treatment")
  expect_gt(result$expected_lift, 0)
})

test_that("equal rates are inconclusive", {
  result <- beta_ab_test(10000, 1200, 10000, 1205, draws = 50000, seed = 1)
  expect_lt(result$prob_treatment_better, 0.95)
  expect_gt(result$prob_treatment_better, 0.05)
  expect_equal(result$decision, "continue")
})

test_that("credible interval brackets the observed lift", {
  result <- beta_ab_test(20000, 2400, 20000, 2800, draws = 50000, seed = 2)
  expect_lt(result$credible_interval[1], result$expected_lift)
  expect_gt(result$credible_interval[2], result$expected_lift)
})
