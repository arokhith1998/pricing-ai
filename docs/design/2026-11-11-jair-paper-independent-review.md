---
title: Independent peer review of the JAIR draft "When Does Causal Correction Help Discount Recommendation?"
created: 2026-11-11
updated: 2026-11-11
tags: [research, jair, review]
status: draft
source: research/jair-discount-causality/paper/main.tex (Draft 0, 2026-11-11)
---

# Independent review: "When Does Causal Correction Help Discount Recommendation? Confounded Discounts in Negotiated Pricing"

Reviewer stance: critical, written as a JAIR referee would write it. Everything below refers to `main.tex` as it stands on 2026-11-11, the eight files in `paper/tables/`, `paper/data/`, and `refs.bib`. Where I looked beyond the manuscript (the result CSVs and experiment scripts in `research/jair-discount-causality/`), I say so, because a real reviewer would only see that material if it were released.

## 1. Paper metadata

| Field | Value |
|---|---|
| Title | When Does Causal Correction Help Discount Recommendation? Confounded Discounts in Negotiated Pricing |
| Paper type | Analysis plus benchmark paper. It states explicitly that it proposes no new estimator. |
| Domain | Causal inference for decision support; pricing and revenue management; learning from logged human decisions |
| Theory | 4 propositions on a single-index probit model, 2 lemmas, 1 corollary, 1 proposition on observational equivalence |
| Experiments | Fully simulated. One generator family, 30 books per cell (10 for the capacity sweep), 2,000 and 20,000 training deals |
| Length | About 16 pages with the checklist |
| State | Draft 0. The header says proofs have not been checked by a human and several bibliography entries are unverified |

## 2. Executive summary

Overall assessment: not ready for submission. My recommendation in its current form is Weak Reject (major revision needed), confidence Medium.

The paper asks a good question and the answer it gives is practically useful: a monotone constraint on a confounded win model fixes the look of the curve and not the decision, and a leniency instrument can fail in ways that standard diagnostics miss. The mathematics is mostly correct. I found no outright false theorem. The problems are of four other kinds.

1. Several propositions are much weaker than the sentences that cite them. Proposition 4 (regret) is a boundary bound, a Taylor expansion and a first-order condition; it does not show that regret is "flat in the bias for small biases and then rises sharply", and under the proposition's own assumptions (concave g, linear probit belief) that sentence is false at first order. Lemma 2 (direction) is a comparative static of a believed probit curve and is cited as showing something about the nonparametric recommendation d_u. Proposition 5 part 3 is formally true but vacuous when leniencies are distinct, and the paper's own Table 6 contradicts the reading the text gives it.
2. At least six statements in the prose do not match the tables. The most damaging are: "at 500 trees the reverse holds" (Table 2 shows both directions equally harmful at 500 trees); "the capacity of the win model moves regret by more than confounding does" (Table 2 shows the opposite); "On books of a few thousand deals the correction did not improve on the uncorrected model" (Table 3 shows improvements of 7 to 15 points at 2,000 deals under whale confounding); and "within a point of an oracle" (true in Table 3, false for the same nominal configuration in Tables 4, 5 and 7, where the corrected model loses 2.4 to 2.9% against an oracle at about 0.2%).
3. The headline empirical result for the monotone constraint (4 to 11 points) comes from one corner of the design: a tree model that already loses 9% with no confounding at all, searched over a 0 to 40% grid that extends well outside the support of historical discounts. With the clip the cost is under a point, and at adequate capacity it is within noise. The theory assumes the historical discount has positive density on the whole decision interval, so the theory does not cover the regime that produces the headline number.
4. All evidence is simulated from one generator written by the author, described as following "a commercial deal-analytics product". There is no real data, not even real covariates, yet the abstract calls the benchmark "semi-synthetic". The literature positioning is thin, with open TODOs in the related work, and the main theoretical tools (isotonic regression, non-testability of exclusion restrictions proportional to the first stage) are known results that are not cited.

For JAIR specifically, the desk-rejection risk is high. The paper applies known techniques to one application without a new method, and it reads as a revenue-management or applied econometrics paper.

The core is salvageable. A version that (a) restates the theory at the strength it actually has, (b) fixes the prose to match the tables, (c) re-centres the constraint result on what survives clipping and adequate capacity, (d) adds at least one real-covariate or real-data check, and (e) releases the benchmark with a documented protocol, would be a credible moderate contribution, more naturally at an operations or marketing venue or at a benchmark track.

## 3. Summary of contributions

Claims as stated by the paper, the evidence offered, and my rating of the evidence.

| # | Claim | Evidence offered | Rating |
|---|---|---|---|
| C1 | In a linear-index model the monotone-constrained and unconstrained models recommend the same discount for every strength and direction of confounding | Proposition 2, Corollary 1, built on Lemma 1 | Strong (population statement; proof correct) |
| C2 | With a saturating response the constrained model recommends weakly less discount, and has weakly higher regret whenever the unconstrained model already under-discounts | Proposition 3 | Adequate. Parts 1 to 3 are proved. Part 4 is conditional on d_u <= d*, a condition never characterised in terms of the model's primitives |
| C3 | The constraint costs 4 to 11 points of revenue under moderate to strong confounding at production capacity | Table 1 | Weak. Correct numbers, but only under rescue confounding, only on the unrestricted sweep, only at a capacity that loses 9% unconfounded. Table 2 shows the effect vanishing at higher capacity; the clip shows it vanishing inside the data support |
| C4 | Regret is flat in the bias for small biases and then rises sharply | Proposition 4 | Weak to missing. The proposition does not link regret to the bias; see the proof check |
| C5 | The harmful direction of confounding flips between an under-fitting model and a well-fitting one | Table 2, Table 3, Figure 2 | Weak. Within the tree family (Table 2) high capacity is harmed about equally in both directions. The "flip" is a comparison of two different model classes |
| C6 | At realistic sample sizes capacity moves regret by more than confounding does | Table 2 | Missing. Table 2 (20,000 deals only) shows confounding moving regret by 8 to 21 points at fixed capacity and capacity moving it by 7 at rho = 0 |
| C7 | A leniency control function is within a point of an oracle on 20,000 deals with random assignment | Table 3 | Adequate in Table 3, contradicted by the "valid" rows of Tables 5 and 7 and the 12-rep row of Table 4 |
| C8 | If lenient reps are weaker or stronger sellers the corrected model is worse than the uncorrected one, and no test on the deal data can detect it | Proposition 5, Tables 5 and 6 | Adequate for "weaker", missing for "stronger" (not run). At rho = -0.6 corrected and naive tie at 9.5. The non-detectability is a correct observational-equivalence result, subject to the caveats in the proof check |
| C9 | Under sorting on unrecorded quality the corrected model is worse than naive and the balance test and first-stage diagnostics pass | Table 7 | Adequate for the balance test. The first-stage F is asserted and not reported in any table. The paper's own rep test flags 29 to 86% of sorted books, which the text plays down |
| C10 | A robust (minimax over a sensitivity range) recommendation dominates deferral to a default | Table 5, one sentence on abstention | Weak. The abstention experiment is not tabulated, the only fallback tried is the segment median, and the fixed range contains the truth by construction |
| C11 | A released benchmark for decision-focused and causal policy learning under controlled assumption violations | Section 5 | Weak. Not yet released, licence not chosen, generator not fully specified in the paper, no baseline from either literature is actually run on it |

## 4. Strengths

1. The question is sharply posed and practically important (Section 1). "Does forcing the right sign also correct the recommendation?" is a question practitioners actually face, since monotone constraints in gradient boosting are a one-line change. Scoring by revenue regret against a known causal curve (Section 5) is the right metric and is what the bid-response literature usually lacks.
2. Lemma 1 has a clean, self-contained proof. The first-order argument with the sign structure around the point s is correct and short, handles both pooling cases, and gives uniqueness. I checked it line by line and against the max-min formula for isotonic regression (Section 7 below). It gives Proposition 2 and Corollary 1 immediately.
3. The paper reports results against its own thesis. Table 2 shows that the constraint's cost disappears at higher capacity and that a cost appears under whale confounding that the theory does not predict; Table 3 shows the naive model beating the corrected one at 2,000 deals under rescue confounding; Section 3 states the condition on part 4 of Proposition 3 and says when it can fail. This honesty raises my trust in the numbers.
4. The instrument-failure experiments (Tables 5, 6, 7) are well designed as a set: valid, aligned, partly aligned and unaligned skill, then territory and sorting assignment, each with the diagnostic a practitioner would run. The finding that the balance test passes at its nominal rate under sorting while the corrected model loses 12 to 21% (Table 7) is the most valuable empirical result in the paper.
5. The remark "A use for monotonicity" (Section 4) is a nice observation: the same belief that is harmful as a constraint on the uncorrected model works as a falsification check on the corrected one. It deserves to be promoted from a remark to a tested claim.
6. Paired comparisons by book with standard errors are reported for the constraint experiment (Table 1), and the reproducibility checklist is filled in candidly, including the "no" for the execution environment.

## 5. Weaknesses

### Major

**W1. Proposition 4 does not support contribution 2 (Section 3.3, Introduction item 2).**
The Introduction says "Regret is flat in the bias for small biases and then rises sharply (Proposition 4)". Part 2 of the proposition says regret is quadratic in the decision error (d_hat - d*). Nothing in the proposition maps the bias rho to (a_hat, b_hat) or to d_hat. Worse, the proposition assumes g concave and a believed curve Phi(a_hat + b_hat d). That belief is misspecified unless g is linear, so d_hat differs from d* at rho = 0 in general, and then regret(rho) is approximately (1/2)|R''(d*)| (d_hat(0) - d* + d_hat'(0) rho)^2, which has a first-order term in rho. "Flat for small biases" holds only when the model is correctly specified at rho = 0. The paper's own Table 2 shows a 9.0% regret at rho = 0 for the shipped tree model, the exact case where the flatness claim fails. "Rises sharply" is not proved anywhere; part 3 shows only that the recommendation reaches the floor at a positive slope.
Impact: one of the three headline contributions rests on a proposition that does not say what is claimed.
Fix: either (a) restrict to the linear-index, correctly specified probit, write a_hat(rho) and b_hat(rho) from Proposition 1, prove d_hat(0) = d*, differentiability of d_hat in rho via the implicit function theorem (the machinery is already in Lemma 2), and conclude regret = O(rho^2); then give the threshold rho at which the floor is reached, using part 3 with a_hat(rho) = (alpha - beta rho m / sigma_d)/s(rho); or (b) drop the claim and describe Proposition 4 as what it is.

**W2. The headline constraint result sits outside the theory's assumptions and outside the data support (Section 6.1, Tables 1, 2, 8; Lemma 1's hypothesis on mu).**
Lemma 1 and Proposition 3 assume the historical discount distribution mu has a positive density on all of [d_lo, d_hi]. The experiments search a grid from 0 to 40%. From the generator description the residual standard deviation is 3.5 points around segment means near 12%, so mass near 0 and above 25% is negligible. The 30.5% regret and the +11.0 difference are therefore produced by how boosted trees extrapolate, not by the population monotone fit. When the search is clipped to the observed range, the cost of the constraint is 0.3 to 0.9 points (Table 1). When capacity is adequate, it is +0.1 (2.1) and -1.5 (1.9) (Table 2). And the baseline it is compared against loses 8.7% with no confounding at all.
Impact: a referee will say the "4 to 11 points" is an artefact of an under-fitted model evaluated off-support, and that the defensible finding is "under a point once you clip".
Fix: make the clipped sweep the primary analysis; run the capacity sweep with the clip and with 30 books (already a TODO); add a population-level numerical illustration of Proposition 3 (the monotone fit computed by quadrature for the benchmark's generator, as in Figure 1) so the reader can see how much of the cost is the population mechanism and how much is finite-sample extrapolation; report the result for a well-specified flexible model with and without an isotonic constraint.

**W3. Prose and tables disagree in at least six places (Sections 1, 6.2, 6.3, 7; Tables 2, 3, 5, 8).**
Listed in full in Section 6.2 of this review. The four that matter most:
- "the small model is nearly unaffected by whale confounding and badly affected by rescue confounding, and at 500 trees the reverse holds". Table 2 at 500 trees: rescue 11.0, 10.3, 11.9; whale 11.0, 12.2, 12.8; unconfounded 1.8, 2.7, 4.9. Both directions cost about 8 to 10 points. The reverse does not hold.
- "At realistic sample sizes, the capacity of the win model moves regret by more than confounding does". Not supported by any table; Table 2 shows the opposite at 20,000 deals and there is no capacity sweep reported at 2,000.
- "On books of a few thousand deals the correction did not improve on the uncorrected model in our experiments" (Guidance). Table 3 at 2,000 deals: naive 11.4, 17.2, 18.8 against corrected 4.1, 3.3, 3.3 for rho = +0.3, +0.6, +0.9. Table 4 at 2,000 deals, rho = +0.6: -9.8 to -11.5.
- "Under rescue confounding the naive model does better than either" at 2,000 deals. At rho = -0.9 the naive model is the worst of the three (8.6 against 7.4 and 7.0).
Impact: these are the sentences a referee checks first. Each one found reduces trust in the rest. The abstract's conclusion ("worth its variance only when assignment is rule-based and the book is large") inherits the third error.
Fix: correct each sentence; qualify by direction of confounding; add a script that asserts every number quoted in prose against the CSVs (the repository already has `lint.py` and `make_paper_assets.py`, so this is cheap).

**W4. The corrected model's performance under a valid instrument is inconsistent across tables and heavy-tailed (Tables 3, 4, 5, 7).**
For 20,000 deals, random assignment, valid instrument, rho = -0.6, the corrected regret is 0.5 (0.1) in Table 3, about 2.4 implied by the 12-rep row of Table 4 (naive 2.2 plus 0.2), and 2.9 (0.9) in Tables 5 and 7. At rho = 0 it is 0.3 against 1.3 (0.5). In Tables 5 and 7 the corrected model is worse than the naive model under a valid instrument at rho = -0.6 and rho = 0. The paper does not explain why the same nominal configuration gives different answers. From the result files (not visible to a referee), the cause appears to be a different implementation or book layout between the spline experiment and the exclusion and assignment experiments, and a heavy right tail: in `exclusion_full.csv` the "valid, rho = -0.6" corrected regret has mean 2.87, median 0.54 and maximum 18.7 across 30 books. A few books fail badly even when every assumption holds.
Impact: the claim "within a point of an oracle" is true for one of three implementations. Means with standard errors hide that the correction occasionally produces a catastrophic recommendation under ideal conditions, which is arguably a finding in itself.
Fix: use one implementation of the control function for all tables or explain the difference; report medians and upper quantiles (or the share of books with regret above 5%) next to means; investigate and describe the failing books.

**W5. Proposition 5 part 3 is vacuous as stated and the surrounding text over-reads it (Section 4; Table 6).**
Part 3: "If s_r = s(b_r) for any function s, then Y is independent of r given (x, d, v)." With finitely many reps whose leniencies are distinct (probability one for continuous draws), every skill vector is a function of leniency, and (x, d, v) determines b_r and hence r. So the conditional independence holds for any skill at all, including the "unaligned" component e_r that the text says "is visible". Table 6 shows the rep test flagging unaligned skill in 100% of books, which would be impossible if part 3 were the reason the test lacks power. What is actually true, and what part 1 proves, is that the component of skill that is linear in leniency is absorbed by the additive terms in d, x and v of the model the test is run in. The detectability of e_r comes from the parametric (additive) form of the test model, not from conditional independence.
Impact: a careful referee will flag part 3 as proving too much, and the sentence "only the component e_r unrelated to leniency is visible" as unsupported by it.
Fix: delete part 3 or restate it relative to a model class: "for a test based on a model additive in h(x), g(d) and a function of v, the projection of s_r on b_r is not identified separately from g; the residual from that projection is". Then the decomposition s_r = kappa b_r + e_r follows from part 1 directly.

**W6. External validity: one synthetic generator, no real data, and a mislabelled benchmark (Sections 5, 9; abstract).**
The abstract says "semi-synthetic benchmark". Section 5 says the covariates are "drawn as in the synthetic generator of a commercial deal-analytics product". That is fully synthetic. Semi-synthetic in this literature (for example Bockel-Rickermann et al., which the paper cites) means real covariates with simulated outcomes. The theory is a probit with normal latent quality; the benchmark is a logit with a tanh response, so the closed forms in Section 3 do not hold exactly in the benchmark and no check of the size of the gap is given. The response 1.3 tanh(d/0.05) is "essentially exhausted by a 10% discount", which is what makes the mean optimal discount (8.6%) fall below the mean historical discount (about 12%) and is the configuration in which Lemma 2 says rescue confounding lowers the recommendation. Other shapes are not tried. From the generator code, rep leniency has a standard deviation (3.5 to 4.5 points) as large as the deal-level residual (3.5 points), giving first-stage F statistics above 20,000 at 20,000 deals; real leniency instruments are far weaker.
Impact: every empirical conclusion is conditional on one hand-built data-generating process from an interested party. For JAIR this is the central reproducibility and generality concern, and the conclusions in the abstract are stated without that qualifier.
Fix: call the benchmark synthetic; add the planned real-covariate check; vary the response shape (linear, slower saturation, optimum above the historical mean), the link (probit to match the theory), the leniency spread relative to the residual, and the distribution of latent quality; name the commercial product and declare the interest.

### Further substantive weaknesses

**W7. Lemma 2 is cited for something it does not show (Section 3.2 after Proposition 3; Section 3.3).**
"Lemma 2 below shows that mild rescue confounding can push d_u above d*". Lemma 2 is about a believed probit-linear curve whose value at m is held fixed while its slope varies. d_u in Proposition 3 is the recommendation of a model that believes the nonparametric pi with concave g. Also, by Proposition 1, changing rho changes the denominator sqrt(1 + beta^2 (1 - rho^2)) as well as the numerator, so the value of the curve at m is not fixed unless alpha + g(m) = 0. The link holds to first order at rho = 0 (the derivative of the denominator in rho is zero there), but that is not said, and no example is given in which d_u > d* actually occurs.
Fix: differentiate the first-order condition for pi directly. With k(d) = alpha + g(d) + beta rho (d - m)/sigma_d and z = k(d)/s, at rho = 0 one gets sign(d d_u / d rho) = sign(1 - g'(d*)(d* - m)(z + r(z))/s), the same structure with b_hat replaced by g'(d*)/s. State it as a corollary and give one numerical example where the sign is negative.

**W8. Sorting is claimed to be equivalent to skill, and undetectable, more strongly than shown (Section 4 remark on sorting; Section 6.5; Table 7).**
"E[q | r] varies with b_r and enters the outcome equation exactly as delta s_r does." Under sorting q is no longer independent of r, the conditional distribution of q given r can differ in variance and shape and not only in mean, and because v is correlated with q the leave-one-out leniency itself is contaminated by E[v | r]. So the equivalence is not exact. Empirically the rep test flags 29%, 79%, 44% and 86% of sorted books at 20,000 deals. The text calls this "some power" and says it "comes from the mismatch between rank-based sorting and the additive form of the win model and should not be relied on". No experiment isolates that explanation. The Introduction's heading "its failures cannot be seen in the data" is therefore proved for exactly-linear aligned skill only; for sorting, which the paper itself calls the more plausible case, the benchmark shows the failure is often seen.
Fix: state the sorting result as empirical; add a sorting mechanism that shifts only E[q | r] linearly in b_r (the case where Proposition 5 part 1 would apply) and show the rep test's rejection rate falls to nominal there; report the rep test at 2,000 deals in the table (from the result files it is 4 to 33%).

**W9. The robust rule's advantage is partly by construction and the deferral comparison is not reported (Section 6.4; Table 5).**
The fixed range is +/-0.3 and the true skill effect is 0.3; the paper says so ("contains the true direct effect by construction"), but then reports "the best worst case, 4.0%" as a result and gives guidance from it. Under sorting +0.6 the same rule loses 11.7 to 13.7% (Table 7), so the worst case across the paper's own scenarios is 13.7, not 4.0. The calibrated rule costs about 3 points against the plain correction when skill is visible but unaligned (4.0, 3.7, 3.4 against 2.8, 0.8, 0.6), which the text does not mention. The abstention result ("worse ... by 3.2 to 4.4 points") has no table. From the result files, the abstaining variant of the fixed rule has the same regret as the segment median to two decimals in the valid scenario, which suggests it abstains on essentially every deal; if so the comparison says nothing about deferral in general.
Fix: tabulate the abstention experiment with the abstention rate; try ranges that do not contain the truth (for example +/-0.15 and +/-0.6); soften the Related Work sentence "choosing robustly dominates deferring".

**W10. Statistical reporting is thin for the claims made (all tables).**
Means and standard errors over 30 books, 10 for Table 2; no hypothesis tests; no correction for the many cells compared; paired standard errors only in Tables 1, 2, 4 and 8. Claims such as "six reps do about as well as fifty" rest on differences such as +4.8 (1.5) against +2.2 (1.1) at 2,000 deals and -14.1 (0.7) against -11.0 (0.5) at 20,000, the second of which is a significant difference in favour of six reps and goes unremarked. "Nine of the twelve sorting cells" counts 18.8 against 19.5 (0.5) and 5.2 against 5.8 (0.5) as wins. The "share of books flagged" in Tables 6 and 7 includes values such as 9%, 29% and 79% that cannot arise from 30 books; they are pooled over the three rho values (90 books), which the captions do not say.
Fix: report paired differences with confidence intervals for every comparison the text draws; state denominators; use 30 books everywhere; add medians.

### Minor weaknesses are listed in Section 9.

## 6. Methodology assessment

### 6.1 Ratings

| Dimension | Score (1 to 5) | Justification |
|---|---|---|
| Soundness | 3 | The formal statements are correct or correct up to small unstated conditions, but three of them are cited for claims they do not establish and several prose claims contradict the tables. |
| Novelty | 2 | Lemma 1 is a special case of the classical isotonic regression characterisation and Proposition 5 is a standard observational-equivalence argument; the new element is the decision-level framing and the combination, with no new method. |
| Reproducibility | 3 | Seeds, scripts and raw CSVs exist and tables are generated mechanically, but nothing is public, the environment is not described, the generator is only sketched in the paper, and the same nominal configuration gives different results in different tables. |
| Experimental design | 2 | One synthetic generator, a baseline model that is badly under-fitted without confounding, a search grid far outside the data support, no real data, and no competing method from the causal policy learning or decision-focused learning literatures. |
| Statistical rigor | 2 | Means and standard errors only, heavy-tailed outcomes summarised by means, 10 replications for one table, no tests, undeclared pooling, and several conclusions drawn from differences within one or two standard errors. |
| Scalability and generality | 2 | Population theory for a single cohort with one scalar confounder and normal errors; experiments at two sample sizes on one response shape; no evidence the conclusions carry to other generators or to real deal books. |

### 6.2 Prose against tables: full list of checks

Matches (verified): 4.3 to 11.0 points (Table 1); 30.5% to 5.2% with the clip (Table 1); 9.0% and 1.8% at rho = 0 (Table 2); constraint cost within noise at the two largest capacities and a cost under whale confounding appearing (Table 2); 18.4% worst naive regret (Table 3); corrected within a point of the oracle in Table 3 (largest gap 0.9 at rho = -0.9); "both lose 3 to 8%" at 2,000 (Table 3); 7.6 to 9.5% with aligned skill (Table 5); rep test rates and tau_hat (Table 6); balance test 100% for territory and 5 to 7% for sorting (Table 7); 12 to 21% under positive sorting (Table 7); nine of twelve sorting cells (Table 7, two of the nine within noise); Figure 1 picks 8.9, 5.7, 3.1 (data/curves_picks.txt); Figure 2 data agree with Tables 1 and 3.

Mismatches or unsupported statements:

| # | Statement | Where | What the tables show |
|---|---|---|---|
| M1 | "at 500 trees the reverse holds" | Sec. 6.2 | Table 2: at 500 trees rescue 10.3 to 11.9, whale 11.0 to 12.8. Both harmful. |
| M2 | "capacity of the win model moves regret by more than confounding does" | Intro, item 2 | Table 2: confounding moves regret by 21.2, 10.1, 9.2, 9.5, 7.9 points across rho at the five capacities; capacity moves it by 7.2 at rho = 0. No 2,000-deal capacity table is reported. |
| M3 | "On books of a few thousand deals the correction did not improve on the uncorrected model" | Guidance | Table 3 (2,000): improvements of 7.3, 13.9, 15.5 points for rho = +0.3, +0.6, +0.9. Table 4 (2,000, +0.6): -9.8 to -11.5. |
| M4 | "Under rescue confounding the naive model does better than either" (2,000 deals) | Sec. 6.3 | True at -0.6 and -0.3, false at -0.9 (8.6 against 7.4 and 7.0). None of the three differences is clearly outside noise on the unpaired standard errors given. |
| M5 | "within a point of an oracle on books of 20,000 deals with randomly assigned reps" | Intro, abstract | True in Table 3. In Tables 5 and 7 the valid, random rows give corrected 2.9, 1.3, 1.4, worse than naive at rho = -0.6 and 0. |
| M6 | "reduces the worst regret of the naive model from 18.4% to 0.5%" | Sec. 6.3 | 0.5 is the corrected regret at rho = +0.9. The corrected model's own worst case in Table 3 is 1.2 (rho = -0.9). |
| M7 | "the corrected model is worse than the uncorrected one" if lenient reps are "weaker or stronger" | Intro, abstract | Only "weaker" was run. At rho = -0.6 the two tie (9.5, 9.5). |
| M8 | "Under whale confounding it makes little difference" | Sec. 6.1 | Differences are -0.1, -0.4, -0.7 (0.2): the constraint helps, significantly at +0.9. Proposition 3 predicts exactly zero in the population, so this is a finite-sample effect worth a sentence. |
| M9 | "the cost of the constraint to under a point"; "Results at 2,000 deals are similar" | Sec. 6.1 | At 2,000 the clipped difference is +1.3 (0.2) at rho = -0.9, and the unclipped constraint costs +2.2 (0.7) with no confounding at all. |
| M10 | "the unconstrained model produces a visibly decreasing curve for most deals ... and the constrained model for none" | Sec. 6.1 | No table or figure. (The result file has a `curve_falls_share` column; report it.) |
| M11 | "The first-stage F statistic is, if anything, larger under sorting" | Sec. 6.5 | No F statistic appears in any table. (From the result files the mean is about 22,000 random against 25,000 under sorting; also note it is a plain, not cluster-robust, F.) |
| M12 | abstention "was worse ... by 3.2 to 4.4 points" | Sec. 6.4 | No table. |
| M13 | "nearly harmless" for territory assignment | Sec. 6.5 | Corrected 4.1, 3.4, 4.0 (se 1.2 to 1.3) against 2.9, 1.3, 1.4 under random assignment, and worse than naive at rho = -0.6 and 0. |
| M14 | "at a price of about three points when nothing is wrong" | Sec. 6.4 | Against the corrected model the price is 1.1, 2.4, 2.0 points; against the naive model at rho = 0 it is 3.5. State which comparison. |
| M15 | "A win model that under-fits the response is biased toward too little discount whatever the data" | Guidance | One generator, one response shape, mean recommendation at rho = 0 only. |
| M16 | abstract: "under a saturating response it lowers the recommendation and raises regret" | Abstract | Proposition 3 part 4 is conditional on d_u <= d*; Table 2 shows no cost at high capacity. |

## 7. Proof-by-proof check

Notation as in the paper. I worked through each proof by hand.

### Model set-up (Section 3, before Proposition 1)

- The discount equation makes d normal on the whole real line, while the seller chooses d in [d_lo, d_hi] within [0, 1) and Section 3.2 introduces "the distribution of the historical discount on [d_lo, d_hi], assumed to have a density that is positive throughout". These are consistent only if mu is read as the normal law truncated to the interval. Conditioning on d is unaffected by truncation, so pi is unchanged, but this should be said.
- Independence of epsilon from (q, eta) is used in the proof of Proposition 1 and never stated. State it.
- sigma_d and rho are both functions of gamma and sigma. Statements such as "for every rho" hold sigma_d fixed implicitly (the benchmark does this by design). Say so.

### Proposition 1 (observational curve)

Statement: correct. Proof: complete apart from the unstated independence of epsilon.
- Formula (4): correct. q | d ~ N(rho (d - m)/sigma_d, 1 - rho^2); the composite noise has variance 1 + beta^2 (1 - rho^2).
- (i) Correct for rho > 0 given theta > 0, beta > 0.
- (ii) Correct.
- (iii) "the observational curve is the causal curve rotated about the mean historical discount, up to scale". Imprecise. At d = m, pi(m) = Phi((alpha + g(m))/sqrt(1 + beta^2 (1 - rho^2))) and p*(m) = Phi((alpha + g(m))/sqrt(1 + beta^2)). These differ unless rho = 0 or alpha + g(m) = 0. The rotation is of the index numerator only; the two probability curves do not cross at m. This matters because Lemma 2 is motivated by "fix the value of the believed curve at m". Reword as: "the numerator of the index is the causal numerator plus a term that vanishes at d = m".
- Remark after Proposition 1: correct. d b_obs / d rho at 0 equals (beta/sigma_d)/sqrt(1 + beta^2) > 0, and at rho near -1 the slope exceeds b* when theta (1 - 1/sqrt(1 + beta^2)) > beta/sigma_d.

### Definition of the monotone fit (equation 5)

- The claim "A probabilistic classifier constrained to be non-decreasing in discount estimates, in the population, the function pi_tilde" needs two conditions: the model class contains all non-decreasing functions of d (per covariate cell), and the loss is the log loss. Boosted trees with LightGBM's monotone constraints satisfy the first only in the limit and the enforcement method restricts the class in finite samples. Worth one sentence.
- The same minimiser is obtained for squared loss and any Bregman loss; this is classical and should be cited, not re-derived silently.

### Lemma 1 (monotone fit of a single-peaked curve)

Statement: correct. Proof: correct, with small gaps that are easy to close. No error found.

- Existence of t. "h(t) = pi(t) - M(t) is continuous on [d_lo, d_p], because mu has a density and mu((t, d_hi]) > 0 there." Correct; it uses d_p < d_hi and the positive density. "h(d_p) >= 0 because pi(d_p) is the maximum of pi." Correct. The intermediate value theorem gives t in (d_lo, d_p]. Not stated: t need not be unique. I checked that this is harmless. If h(t1) = 0 then for t > t1 in [d_lo, d_p], pi is non-decreasing and M'(t) = -h(t) mu'(t)/mu((t, d_hi]) <= 0, so h stays >= 0 and can return to 0 only if pi is constant, equal to c, on [t1, t]. All zeros of h give the same candidate f*. Add a sentence.
- The candidate. Correct. f* is non-decreasing because t <= d_p, and continuous at t because pi(t) = c. "takes values in a compact subset of (0,1)": correct by continuity of pi on a compact interval.
- Sign structure. "Let s = sup{x in A : pi(x) >= c}." The set must be non-empty for s to be defined; this is not shown. It is true: in case (a) it contains d_lo; in case (b), if t < d_p it contains (t, d_p], and if t = d_p then pi <= c on A with mean c over A, so pi = c on A by continuity and positivity of the density. "the set where pi >= c is an interval starting at the left end of A": correct. In case (b) the left end t is not in A; the argument goes through by continuity.
- Optimality. The convexity inequality and the expression for l'(u) are correct. "Integrating" requires L(f) to be finite for every competitor. It is, because a non-decreasing f from [d_lo, d_hi] to (0,1) is bounded between f(d_lo) > 0 and f(d_hi) < 1; say so. The step "(c - pi(x)) f(x) >= (c - pi(x)) f(s)" is correct on both sides of s, and f(s) is defined because s lies in [d_lo, d_hi]. The conclusion L(f) >= L(f*) holds.
- Uniqueness. "Uniqueness follows from the strict convexity of l." One line is missing: the feasible set is convex and L is strictly convex as a functional modulo mu-null sets, so two minimisers that differed on a set of positive measure would have a midpoint with strictly smaller loss.
- A real, if small, gap for later use: uniqueness is "up to mu-null sets", but Proposition 3 part 3 uses pointwise values of pi_tilde in an argmax. A non-decreasing function equal to f* almost everywhere must equal the continuous f* at every interior point, but it may differ at the two endpoints (lower at d_lo, higher at d_hi). A version with a jump up at d_hi could change the argmax of (1 - d) pi_tilde(d). Fix: define pi_tilde as the continuous representative, or as the right-continuous one, in the statement.
- Case (a) with d_p = d_lo (pi non-increasing) is covered and is what Proposition 2 uses.
- Cross-check. The max-min formula for isotonic regression gives pi_tilde(d_lo) = min over v of the mean of pi on [d_lo, v]. For a single-peaked pi the running mean first rises and can only fall later, so the minimum is at an endpoint: min(pi(d_lo), integral of pi). This reproduces cases (a) and (b). The lemma is therefore a special case of a textbook result and should be presented and cited as such.

### Proposition 2 (monotone fit, linear index) and Corollary 1 (decision neutrality)

Statements: correct. Proofs: complete.
- b_obs < 0 gives pi strictly decreasing, d_p = d_lo, pi(d_lo) >= M(d_lo), case (a). b_obs = 0 gives a constant pi, covered by the first branch.
- Corollary 1: when b_obs < 0 both (1 - d) pi(d) and (1 - d) c are strictly decreasing, so both recommend d_lo. Correct.
- Scope that should be stated in the corollary itself: population limit, a model class containing pi, mu with full support on the decision interval, normal confounding (so that pi is monotone in the linear case). The Introduction's "for every strength and direction of confounding" is correct within that scope. With any non-normal confounder pi need not be monotone under a linear index and neutrality can fail.

### Proposition 3 (saturating response)

Statement: correct. Proof: complete for what is stated.
- Part 1. k is concave, hence quasi-concave; composition with an increasing map preserves this. Correct. "single-peaked" includes monotone cases with the peak at an endpoint; fine.
- Part 2. Correct by Lemma 1 (continuity of pi follows from continuity of g).
- Part 3. I checked each case. In case (b), W_tilde(d) < W_tilde(t) for d > t, so all maximisers lie in [d_lo, t] where W_tilde = W; the tie-breaking argument using "smallest maximiser" is correct. Uses d_hi < 1. Depends on the endpoint convention flagged under Lemma 1.
- Part 4. log R is strictly concave (log(1 - d) strictly concave; log Phi concave and increasing composed with a concave argument). Correct. The conclusion follows.
- What the proposition does not give: any condition on primitives under which d_u <= d*. The paper says so after the proof, but the abstract and the sentence before the proposition ("With a saturating response it increases regret") drop the condition. See W7 for the missing characterisation.
- The sentence "Part 3 is specific to a single-peaked curve; with a dip between two high regions the constrained recommendation can be the higher one" is asserted without an example. Give one or cut it.

### Proposition 4 (regret)

Statement: each part is correct. Proof: complete. The issue is content, not correctness.
- Part 1. Correct and nearly trivial: it holds for any d_hat in the interval and does not use the believed curve at all.
- Part 2. Correct. It assumes g twice continuously differentiable and d* interior, both stated. R''(d*) < 0 strictly, since (log R)'' < 0 and R'(d*) = 0 give R''(d*) = R(d*) (log R)''(d*); the proof says only "<= 0". The limit "as d_hat tends to d*" is taken with no statement of what drives d_hat. Nothing is assumed or proved about differentiability of d_hat in rho, or about d_hat = d* at rho = 0.
- Part 3. Correct. log W_hat is strictly concave for any sign of b_hat; the boundary condition is the sign of the derivative at d_lo. On the believed intercept: the statement says "For a_hat in a bounded set". When the slope changes because rho changes, the intercept changes with it (a_hat = c - b_hat m under the pivot of Lemma 2, or (alpha - beta rho m/sigma_d)/s(rho) under Proposition 1 with linear g). Both stay bounded as b_hat tends to 0, so the conclusion holds, but the proposition should say which path (a_hat, b_hat) follows as rho varies. As written the believed curve is a free object with no connection to the data.
- Consequence: see W1. The proposition does not establish "flat for small biases" (false at first order when the belief is misspecified at rho = 0, which is the proposition's own setting of concave g with a linear probit belief) nor "rises sharply".

### Lemma 2 (direction of the error)

Statement: correct as a statement about a probit-linear believed curve pivoting at m. Proof: correct.
- The derivative of F in b_hat is right, using r'(z) = -r(z)(z + r(z)).
- The implicit-function step: dF/dd = -psi(d) + (1 - d) psi'(d) = (1 - d) psi'(d) at the optimum, and psi'(d) = -1/(1 - d)^2 + b_hat^2 r'(z) < 0 because r' < 0. So dF/dd is non-zero and the implicit function theorem applies; F is continuously differentiable. The proof says "psi is strictly decreasing", which gives psi' <= 0 only; the explicit expression gives the strict inequality and should be written.
- z + r(z) > 0 for all z is used in the interpretation and not stated.
- Unstated assumptions: the optimum is interior and the pivot value c is held fixed. As noted under Proposition 1 (iii), varying rho does not hold the value at m fixed, except to first order at rho = 0.
- Over-reach in the text: "Lemma 2 below shows that mild rescue confounding can push d_u above d*", and "The claim that rescue confounding causes under-discounting therefore does not hold in general". The lemma concerns a different believed curve from d_u, and shows a sign condition, not the existence of a configuration satisfying it. Such configurations do exist (for example a slope near 20 per unit discount with the optimum 10 points above the historical mean gives b (d - m)(z + r(z)) of roughly 4), so the claim is true, but it needs the corollary sketched in W7 and one worked example. In the benchmark the optimum (8.6%) is below the historical mean (about 12%), so the reversal never occurs in any experiment.

### Proposition 5 (leniency-aligned skill is undetectable)

Part 1. Statement: correct. Proof: complete (substitution). The two models define the same random variables (x, r, d, Y), so "the same data ... deal by deal" is accurate.
- What "same data" means should be made explicit: the joint law of (x, r, d, Y) is identical, given that b_r is not observed directly and must be estimated from discounts.
- Does the alternative model satisfy the instrument's assumptions? Yes for the two assumptions the paper lists (no direct effect; (v, u_tilde) independent of (x, r)). It also satisfies the control-function condition that the law of u_tilde given (x, r, v) depends on v only. I checked one further point the paper does not mention: given v, u_tilde equals (beta q + epsilon given v) shifted by -delta kappa v, so the conditional shape and scale of the error are unchanged and only its conditional mean moves linearly in v. A probit or logit control-function model with a flexible function of v therefore fits the alternative model exactly. The equivalence is robust to that parametric choice.
- Unstated conditions under which the equivalence holds: (i) skill exactly linear in leniency; (ii) a first stage exactly additive in b_r with unit coefficient and no interaction of rep with covariates; (iii) no restriction on g or h. If the analyst restricts g (monotone, bounded, saturating, or a spline that cannot represent g + delta kappa d), the alternative model can violate the restriction and the two are distinguishable; the paper's own remark "A use for monotonicity" is an instance. So "no test based on covariates, rep identity, discount and outcome can distinguish it" should read "no test that leaves g and h unrestricted".
- Novelty: this is the classical fact that over-identification tests have no power against direct effects proportional to the first stage (Newey's local power analysis; the identifying assumption of Kolesar et al. 2015 is precisely that direct effects are uncorrelated with first-stage effects). It should be presented as the pricing form of that result with citations, in the same way the paper presents it relative to Chan, Gentzkow and Yu.

Part 2. Correct, with one clarification needed: "causal response to discount" means the effect of d holding the rep fixed. Say so, since in the first model moving a deal between reps changes both d and skill.

Part 3. Formally correct, and vacuous. See W5. With distinct leniencies every skill vector is a function of b_r, and conditioning on (x, d, v) pins down r. The paper's reading ("tests for residual differences between reps have no power against skill that is a function of leniency ... only the component e_r unrelated to leniency is visible") does not follow and is contradicted by Table 6, where unaligned skill, itself a function of b_r in any finite sample, is detected in 100% of books.

Remark (sorting). "enters the outcome equation exactly as delta s_r does" is too strong; see W8.

Remark (a use for monotonicity). "g_tilde is eventually decreasing" requires g' to fall below |delta kappa| inside [d_lo, d_hi]. True for tanh with the benchmark's values; add the condition.

Sensitivity range. delta multiplies leniency (in discount units) while tau_hat is a standard deviation of rep effects on the logit scale. Setting Delta = tau_hat equates quantities with different units unless leniency is standardised (the code appears to standardise; the paper does not say).

### Summary of proof findings

No false theorem. One vacuous statement (Proposition 5 part 3). One imprecise statement (Proposition 1 iii). One definitional gap with consequences (pointwise use of an almost-everywhere-unique fit in Proposition 3 part 3). Four small omissions in Lemma 1 (non-emptiness for s, finiteness of L(f), non-uniqueness of t, one line for uniqueness). Two results cited for more than they prove (Proposition 4 and Lemma 2). One over-broad interpretation (Proposition 5 part 1, "no test").

## 8. Questions for the authors

1. Why does the corrected model's regret under a valid instrument differ between Table 3 (0.5, 0.3, 0.4) and Tables 5 and 7 (2.9, 1.3, 1.4) at the same sample size and rho? Which implementation should a reader take as "the" control function?
2. In the valid scenario of Table 5 at rho = -0.6 and rho = 0 the standard errors of the corrected model are about 5 times those of the naive model. What do the worst books look like, and what fraction of books have corrected regret above 5%?
3. What is the distribution of historical discounts in the benchmark, per segment? What share of deals have a true optimal discount outside the 5th to 95th percentile clip?
4. How large is the population cost of the constraint in the benchmark's generator, computed by quadrature as in Figure 1, as a function of rho? This separates the mechanism of Proposition 3 from tree extrapolation.
5. The oracle in Table 3 at 2,000 deals has regret 7.0 at rho = -0.9 and 3.1 at rho = +0.6. The oracle observes q, so why does its regret depend on rho, and by that much? What is the evidence for "a small-sample tendency of the spline model to over-discount"?
6. Can you characterise, in terms of (alpha, beta, g, m, sigma_d), when d_u <= d* holds for rescue confounding? Does it hold at every rho < 0 in the benchmark?
7. Is the leniency in the generator realistic? What is the ratio of between-rep to within-rep discount variance, and how do the results change when it is reduced by a factor of 4?
8. What happens with aligned skill of the opposite sign (lenient reps are stronger sellers), which the abstract and Introduction both claim covers?
9. How does the rep test behave under a sorting rule that is linear in leniency rather than rank-based? You attribute its power to a functional-form mismatch; can you show it?
10. What learning rate does the "production configuration" use, and which enforcement method for the monotone constraint? Does the result change with a different method?
11. Which product is the "commercial deal-analytics product", and what is the author's relationship to it?
12. Would a simple alternative, for example an isotonic or monotone-spline fit to the control-function-corrected curve, combine the two ideas the paper keeps separate? The remark on monotonicity as a falsification check suggests it.
13. Phillips, Simsek and van Ryzin are characterised as using a control function with rates for similar loans in other regions as the instrument and reporting elasticities raised by 126% to 285%. The bibliography note says only the identification section of a working-paper version was read. Have the figures been confirmed against the published article?

## 9. Minor issues

1. Open TODO markers in the manuscript, listed once: (i) Section 2, read Phillips et al., Karlinsky-Shichor and Netzer, and Bockel-Rickermann et al. in full, add Miao et al. and Gupta and Kamble; (ii) Section 2, read and cite Chyn, Frandsen and Leslie (2025); (iii) Section 2, repeat the search on shape constraints without an instrument; (iv) Section 5, licence, repository, and the real-covariate check on public auto-lending data; (v) Section 6.1, cite LightGBM; (vi) Section 6.2, rerun the capacity sweep with 30 books and the clipped sweep; (vii) Section 7, turn the guidance into a table; (viii) Section 9, conflict of interest and AI-use statements; (ix) nine "author to confirm" items in the reproducibility checklist. Author name and affiliation are placeholders.
2. "semi-synthetic" (abstract) should be "synthetic".
3. The theory is a probit; the benchmark is a logit. Say so in Section 5 and state which results are expected to carry over.
4. Table 3, 4, 5, 6 column headers repeat without a spanning header for the two sample sizes; a reader cannot tell which block is which without the caption.
5. Tables 6 and 7: state that flagged shares pool the three rho values (90 books). Table 7 reports the rep test only at 20,000 deals; add 2,000.
6. Table 2 caption says "Regret of the constrained tree model"; say that the Diff. columns compare with the unconstrained model at the same capacity, and that the first row is the configuration of Table 1.
7. "production model", "shipped", "product" are used interchangeably; pick one and define it. The learning rate of the first four capacity settings is not given.
8. Notation clash: s is the scale in Proposition 3, a point in Lemma 1, a function in Proposition 5, and s_r is skill. delta is a model parameter in equation (6) and the analyst's assumed value in the sensitivity paragraph. b_r (leniency), b_obs, b* and b_hat (slopes) are easy to confuse.
9. Proposition numbering in this review follows the source; the LaTeX labels use the acmart shared counter, so check that "Lemma 2" and "Proposition 4" render as the text expects.
10. The paragraph after Proposition 3 refers forward to Lemma 2; move the lemma earlier or move the paragraph.
11. Figure 1 uses a probit with alpha = -0.5 and beta = 0.55, the benchmark a logit with intercept -0.55 and quality effect 0.55. State how Figure 1's parameters relate to the benchmark and what mu is.
12. "Six reps do about as well as fifty: ... the number of deals, not the number of reps, limits the correction" is a causal reading of a noisy table; soften.
13. Checklist: "Appropriate citations are given for all non-trivial theoretical tools: yes" is not yet true (isotonic regression, control function identification, jackknife or leave-one-out instruments, the Mills-ratio identity). "Proofs of all non-trivial claims: yes" should wait for the fixes in Section 7. "Reported results have not been cherry-picked: yes" should be supported by listing the experiments run and not reported (abstention variants, the cohort rule in the spline experiment, territory at 0.8, quality effect 1.5, which appear in the result files).
14. Bibliography: seven of sixteen entries are marked metadata-only and one is marked unverified from memory (Petrin and Train). Ghoummaid and Shalit lacks pages; NeurIPS 2024 is correct. Bockel-Rickermann et al. is cited as an arXiv preprint; check for a journal version. Kallus and Zhou lacks a DOI.
15. The regret metric is weighted by list price; say whether conclusions change unweighted.
16. "Vendors of pricing software fit a model..." and "a common response is to constrain the win model" are empirical claims about practice with no citation.
17. The Guidance section gives prescriptions ("Use a leniency instrument only where...") that go beyond one simulated generator; phrase as hypotheses.

## 10. Literature positioning (missing related work)

The related-work section is two pages with four open TODOs and sixteen references, three from before 2010 and one from JAIR. For a paper whose contribution is positioning known tools against a decision problem, this is the weakest part after the experiments. The following are directly relevant and not cited. All were confirmed to exist by web search on 2026-11-11 unless marked otherwise; I read abstracts and index records, not full texts.

Price endogeneity, bid-response and offline pricing

- Bertsimas and Kallus, "The Power and Limits of Predictive Approaches to Observational Data-Driven Optimization: The Case of Pricing", INFORMS Journal on Optimization 5 (2023), 110 to 129; arXiv:1605.02347. The closest prior work to the paper's question: bounds on the suboptimality of pricing from a non-causal demand prediction, and a test for optimality, applied to loan rate data. Must be cited and distinguished. https://arxiv.org/abs/1605.02347
- Miao, Qi, Shi and Lin, "Personalized Pricing with Invalid Instrumental Variables: Identification, Estimation, and Policy Learning", arXiv:2302.12670. Offline pricing where the instrument has a direct effect on the outcome, which is exactly the failure in Proposition 5. Probably the "Miao et al." of the TODO. https://arxiv.org/abs/2302.12670
- Biggs, Gao and Sun, "Loss Functions for Discrete Contextual Pricing with Observational Data", arXiv:2111.09933. Decision-level losses for pricing from logged data. https://arxiv.org/abs/2111.09933
- Hartford, Lewis, Leyton-Brown and Taddy, "Deep IV: A Flexible Approach for Counterfactual Prediction", ICML 2017. The standard machine learning reference for instrumented pricing; its running example is price. https://mlanthology.org/icml/2017/hartford2017icml-deep
- Agrawal and Ferguson, "Bid-response models for customised pricing", Journal of Revenue and Pricing Management 6(3) (2007), 212 to 228. The standard reference for the bid-response model the paper calls "the standard tool". https://repository.gatech.edu/entities/publication/44f04717-ebc4-4f15-954e-e7ed83f2a15b
- Tang, Qi, Fang and Shi, "Offline Feature-Based Pricing Under Censored Demand: A Causal Inference Approach", Manufacturing and Service Operations Management 27(2) (2025), 535 to 553. Less central (censoring, not hidden confounding) but part of the recent offline pricing line. https://pubsonline.informs.org/doi/fpi/10.1287/msom.2024.1061
- "Gupta and Kamble" (named in the paper's TODO): I could not identify or verify which paper is meant.

Examiner and judge designs and their failure modes

- Chyn, Frandsen and Leslie, "Examiner and Judge Designs in Economics: A Practitioner's Guide", Journal of Economic Literature 63(2) (2025), 401 to 439. Already in the TODO; it is the source of the diagnostics the paper says "the examiner-design literature recommends" and must be cited for that sentence. https://www.aeaweb.org/doi/10.1257/jel.20241719
- Kolesar, Chetty, Friedman, Glaeser and Imbens, "Identification and Inference With Many Invalid Instruments", Journal of Business and Economic Statistics 33(4) (2015), 474 to 484. Identification when direct effects of many instruments are uncorrelated with their first-stage effects. Proposition 5 is the converse case, direct effects proportional to first-stage effects, and should be framed against this paper. https://www.nber.org/papers/w17519
- Parente and Santos Silva, "A cautionary note on tests of overidentifying restrictions", Economics Letters 115 (2012), 314 to 317. Over-identification tests do not test instrument validity. I confirmed the paper and its abstract; I did not confirm that it contains the proportional-direct-effects statement in the form I describe, which I attribute from memory to Newey (1985, Journal of Econometrics, "Generalized method of moments specification testing"; not verified in this session). https://ideas.repec.org/a/eee/ecolet/v115y2012i2p314-317.html
- Arnold, Dobbie and Hull, "Measuring Racial Discrimination in Bail Decisions", American Economic Review 112(9) (2022), DOI 10.1257/aer.20201653. Quasi-random judge assignment with judge signal quality (skill) modelled explicitly, without first-stage monotonicity. https://www.nber.org/system/files/working_papers/w26999/w26999.pdf
- Mogstad, Torgovitsky and Walters, "The Causal Interpretation of Two-Stage Least Squares with Multiple Instrumental Variables", American Economic Review 111(11) (2021), 3663 to 3698. What a many-instrument estimand means when monotonicity fails; relevant to using many reps. https://www.aeaweb.org/doi/10.1257/aer.20190221
- Bhuller, Dahl, Loken and Mogstad, "Incarceration, Recidivism, and Employment", Journal of Political Economy (2020). A standard applied reference for leave-out stringency with the diagnostics. Existence confirmed; volume and pages not confirmed. https://docs.iza.org/dp11645.pdf
- Angrist, Imbens and Krueger, "Jackknife Instrumental Variables Estimation", Journal of Applied Econometrics 14(1) (1999), 57 to 67. The origin of the leave-one-out construction the paper attributes to Dobbie et al. https://econpapers.repec.org/RePEc:jae:japmet:v:14:y:1999:i:1:p:57-67

Shape constraints under endogeneity

- Freyberger and Horowitz, "Identification and shape restrictions in nonparametric instrumental variables estimation", Journal of Econometrics 189(1) (2015), 41 to 53. Shape restrictions as identifying information when the instrument has few support points, which is the six-to-fifty-rep case. https://econpapers.repec.org/RePEc:eee:econom:v:189:y:2015:i:1:p:41-53
- Chetverikov, Santos and Shaikh, "The Econometrics of Shape Restrictions", Annual Review of Economics 10 (2018), 31 to 63. The survey a referee will expect next to Chetverikov and Wilhelm (2017). https://ideas.repec.org/a/anr/reveco/v10y2018p31-63.html
- Isotonic regression: Barlow and Brunk, "The isotonic regression problem and its dual", Journal of the American Statistical Association (1972); Robertson, Wright and Dykstra, "Order Restricted Statistical Inference", Wiley (1988). Lemma 1 is a special case of results there (pooling characterisation, equivalence across Bregman losses). I am confident these exist but did not verify them by search in this session and give no URL.
- I searched for prior analyses of what a monotone constraint does to the decision when no instrument is used and found none. The search was limited (a handful of queries), so the paper's "We are not aware of" should stay hedged, and the TODO to search again stands.

Decision-focused learning and policy learning under confounding

- Cao, Gao and Yang, "Statistical Inference of Contextual Stochastic Optimization with Endogenous Uncertainty", Optimization Online (2021). Predict-then-optimize against estimate-then-optimize when the decision affects the outcome distribution. https://optimization-online.org/2021/10/8634/
- "Learning Decision Policies with Instrumental Variables through Double Machine Learning", arXiv:2405.08498. Instrumented policy learning in the machine learning literature. Existence and topic confirmed; author list not confirmed. https://arxiv.org/abs/2405.08498
- Bertsimas and McCord, "Optimization over Continuous and Multi-dimensional Decisions with Observational Data", NeurIPS 2018; arXiv:1807.04183. https://arxiv.org/abs/1807.04183
- Gao and Yin, "Confounding-Robust Policy Improvement with Human-AI Teams", arXiv:2310.08824. Deferral under a marginal sensitivity model with heterogeneous human experts; the nearest neighbour of Ghoummaid and Shalit and directly relevant to the abstention experiment. https://arxiv.org/abs/2310.08824
- I searched for work combining decision-focused training losses with an instrument for hidden confounding and found none. That absence, if it survives a fuller search, is a positioning opportunity the paper does not use.

Also missing as basic citations: LightGBM (Ke et al., NeurIPS 2017; in the TODO, not verified here), and a reference for the marginal sensitivity model if the robust rule is compared with Kallus and Zhou.

## 11. Desk-rejection risk for JAIR

Biggest risk: criterion (a), application of known techniques without methodological insight. The paper says of itself "We contribute an analysis and a benchmark and do not propose a new estimator". Its tools are isotonic regression, a control function with a leave-one-out leniency instrument, and a Conley-style sensitivity range, all standard and all imported from statistics and econometrics. The theoretical results are short consequences of known facts. An editor reading the abstract and contributions list will see one application domain, no algorithm, and simulated data. To survive, the paper must make the general insight the headline: "a shape constraint on a model fitted to logged human decisions changes the displayed curve and not the decision, and here is the exact population characterisation and a benchmark with controlled assumption violations". The last sentence of the Introduction gestures at this; the title, abstract and experiments are all about discounts.

Second risk: criterion (b), better suited to a specialised venue. The framing, the vocabulary (bid-response, reps, books, whale deals), the cited literature (Management Science, Marketing Science, AER, QJE, Econometrica) and the guidance section all point to Management Science, Manufacturing and Service Operations Management, Marketing Science or the INFORMS Journal on Data Science. Eleven of sixteen references are economics or operations. The only JAIR citation is the decision-focused learning survey, and no decision-focused learning or causal policy learning method is actually run on the benchmark.

Third risk: criterion (c), grounding in recent state of the art. Present but smaller. The related work has explicit gaps (Section 10), and no recent method (invalid-IV pricing, confounding-robust policy learning, deferral under confounding) is used as a baseline, although the paper claims the benchmark is for testing them.

Mitigation: run two or three recent methods from the machine learning literature on the benchmark (a confounding-robust policy learner, an invalid-IV pricing method, a decision-focused learner); retitle and reframe around learning from logged expert decisions with shape constraints; add a second domain or a second generator; cite JAIR and adjacent machine learning work.

## 12. Recommendation

**Weak Reject in its current form (major revision required before submission). Confidence: Medium.** I am confident in the proof checks, which I did by hand, and in the table checks. I am less certain about novelty relative to literature I could only sample by search, and I could not judge the generator's realism from the manuscript alone.

Contribution class: marginal as written; moderate if the changes below are made. It is not below threshold: the question is good, the mathematics is sound where it is stated carefully, and the instrument-failure experiments are informative.

### Prioritized actionable changes

1. Fix every prose statement that contradicts a table (M1 to M9 in Section 6.2), starting with "at 500 trees the reverse holds", "capacity ... moves regret by more than confounding does", the Guidance bullet on books of a few thousand deals, and "within a point of an oracle". Add an automated check of quoted numbers against the CSVs.
2. Resolve the inconsistency in the corrected model between Table 3 and Tables 4, 5, 7. Use one implementation, report medians and tail shares, and explain the books with regret near 18% under a valid instrument.
3. Rewrite Proposition 4 and the second contribution. Either prove regret = O(rho^2) for the correctly specified linear-index probit with explicit a_hat(rho), b_hat(rho) and the floor threshold, or withdraw "flat for small biases and then rises sharply". State that flatness fails when the model is misspecified at rho = 0.
4. Re-centre the constraint result on the clipped sweep and on adequate capacity. Rerun Table 2 with 30 books and the clip. Add the population (quadrature) cost of the constraint for the benchmark generator so the mechanism of Proposition 3 is separated from tree extrapolation. Drop or qualify "4 to 11 points" in the Introduction and "raises regret" in the abstract.
5. Repair Proposition 5: delete or restate part 3 relative to the test's model class; qualify "no test" with "that leaves g and h unrestricted"; state the linearity and additivity conditions; cite the over-identification and invalid-instrument literature. Tone down "its failures cannot be seen in the data" for sorting, where the rep test rejects in up to 86% of books, and add a linear sorting mechanism to test the functional-form explanation.
6. Close the gaps in Lemma 1 (representative of the monotone fit, non-emptiness for s, finiteness of L, non-uniqueness of t, the uniqueness line), cite it as a case of the classical isotonic regression characterisation, and replace the Lemma 2 citation after Proposition 3 with a direct corollary for d_u plus one numerical example where d_u > d*.
7. Broaden the evidence: a real-covariate or real-data check; a probit generator matching the theory; at least two other response shapes including one with the optimum above the historical mean; weaker leniency; aligned skill of the opposite sign; ranges for the robust rule that do not contain the truth. Call the benchmark synthetic until real covariates are in.
8. Reposition for JAIR: lead with the general insight about shape constraints on models of logged human decisions; run two or three recent machine learning baselines on the benchmark; complete the related work with the references in Section 10 and clear the four TODOs there.
9. Raise the statistical standard: paired differences with confidence intervals for every comparison drawn in the text, stated denominators for flagged shares, 30 books everywhere, the first-stage F and the abstention experiment in tables, and the curve-shape statistic behind the claim that the unconstrained curve visibly decreases.
10. Complete the reproducibility package: public repository and licence, full generator specification in an appendix (including the clipping of discounts and the rep-bias distribution), software versions and hardware, seeds, the learning rate and constraint method of the tree model, the conflict-of-interest and AI-use statements, verification of every bibliography entry against its source, and an honest list of experiments run and not reported.

## 13. What I could not check

- I did not compile the LaTeX or inspect `main.pdf`; numbering and figure rendering are unverified.
- I did not rerun any experiment or the two `verify_propositions` scripts. Table numbers were compared with the prose and, for four specific questions (corrected-model inconsistency, flagged-share denominators, first-stage F, abstention), with the result CSVs.
- I did not audit the generator or estimator code for bugs. The remarks on leniency spread, discount clipping and the abstention variant come from a brief read of `confounded_book.py` and the result files.
- I did not read the full text of any cited or suggested paper. The characterisations of Phillips et al., Karlinsky-Shichor and Netzer, and Bockel-Rickermann et al. in Section 2 of the manuscript are unverified by me. Bibliographic details in `refs.bib` look right from memory for the entries I know but were not checked against sources, except Ghoummaid and Shalit (NeurIPS 2024, confirmed).
- The literature search was a sample (about fifteen queries). Absence of prior work on monotone constraints and the decision is not established.
