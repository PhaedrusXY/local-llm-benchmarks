# Analysis plan

The unit of comparison is a task ID with one fresh generation per model. Analyze the two full suites separately. Keep the five previously generated pilot tasks per suite in a separate diagnostic table. Report original tests and original-plus-expanded tests.

For each configuration and suite, report pass@1 and Wilson 95% intervals. For paired differences, define the effect as NVFP4 minus IQ3. Report the four paired outcome counts and the two-sided exact McNemar/binomial test on discordant pairs. For a conservative 95% paired difference interval, subtract simultaneous 97.5% Clopper–Pearson intervals for the two discordant-cell probabilities using Bonferroni coverage. Apply Holm adjustment across the two primary expanded-suite McNemar tests. Original-test comparisons are descriptive/exploratory.

Report measured response time, correct solutions per generation hour, end-to-end generated tokens per second, server-reported TTFT and decode rates. Use fixed token ranges [0,512), [512,1024), [1024,2048), [2048,4096), [4096,8192), and [8192,16385). Count model and infrastructure failures separately and flag truncation even when a truncated answer passes. Report mean and median generated tokens, distribution quantiles, and expanded accuracy in each length range. Estimate uncertainty in the paired mean token difference by resampling matched tasks within suite (20,000 bootstrap replicates, fixed analysis seed). Report time and throughput changes relative to IQ3.

Uncertainty intervals assume these tasks represent a broader population. They do not capture variability over random model generations. A descriptive association between length and correctness cannot establish that changing the budget would change accuracy. Compare the installed configurations as a whole.
