---
title: JAIR paper, readiness task list
created: 2026-11-11
updated: 2026-11-11
tags: [research, jair, tasks, review]
status: active
source: docs/design/2026-11-11-jair-paper-independent-review.md
---

# JAIR paper: what has to happen before it is ready to submit

**Where it stands.** Draft 0 compiles in the JAIR class (17 pages) with full
proofs and the reproducibility checklist. An independent reviewer agent read
it as a JAIR referee and recommended **Weak Reject in its current form, with
medium confidence**: no false theorem, but several propositions are cited for
more than they prove, some prose contradicted the tables, the headline result
sits partly outside the theory's assumptions, and all evidence is from one
synthetic generator. The full review is in
`2026-11-11-jair-paper-independent-review.md`.

Reviewer ratings (1 to 5): soundness 3, novelty 2, reproducibility 3,
experimental design 2, statistical rigor 2, generality 2.

**Already fixed on 2026-11-11** (same day as the review): nine statements in
the abstract, introduction, experiments and guidance that contradicted the
tables or overstated a proposition. Three of the larger problems are now
marked as TODOs in the text.

**Definition of ready.** Every task in sections A and C is done, the author
can explain and defend every proposition and number without assistance, and a
second independent review comes back at Weak Accept or better.

Owner key: **You** = only the author can do it. **Claude** = can be done in a
working session. **Both** = Claude prepares, you decide or verify.

## A. Blocking: the paper is wrong or indefensible without these

| # | Task | Owner | Why |
|---|---|---|---|
| A1 | Find out why two implementations of the leniency correction disagree. With a valid instrument at 20,000 deals, one loses 0.4% on average (worst book 2.6%) and the other 1.9% (worst book 18.7%; 12% of books above 5%). Keep one implementation, rerun experiments 3 and 5 with it, and report medians and tail shares next to means | Claude | The paper's central positive claim ("within a point of an oracle") is true in one table and false in two others |
| A2 | Restate Proposition 5, part 3. As written it is vacuous: when reps have distinct leniencies, the conditioning variables determine the rep, so the independence holds for any skill. State the result relative to the additive model class, and qualify "no test can distinguish" with its conditions (unrestricted response, skill exactly linear in leniency, additive first stage) | Both | The undetectability result is the paper's most quotable claim and a referee will catch this |
| A3 | Fix contribution 2. Either prove how regret depends on the confounding strength in the linear-index model (explicit fitted intercept and slope, regret of second order in rho, the floor threshold), or present it as an empirical finding only | Both | The regret proposition does not currently connect the bias to the confounding strength |
| A4 | Replace the citation of the direction lemma for "mild rescue confounding can push the unconstrained recommendation above the optimum" with a direct corollary and a numerical example. The lemma is about a different model | Claude | Cited for something it does not show |
| A5 | Close the small gaps in the monotone-fit lemma: specify the continuous version of the fit (uniqueness is only up to null sets but an argmax uses pointwise values), state that the truncated discount distribution is meant, and cite the result as classical isotonic regression after checking the reference | Both | Correct but incomplete; an easy target |
| A6 | Re-centre the constraint result. The 4 to 11 point cost is on a 0 to 40% sweep that goes far outside the data, which the theory (full support on the decision interval) does not cover. Lead with the clipped sweep and an adequately sized model, rerun the capacity table with 30 books and the clip, and add the exact population cost from quadrature | Claude | The headline number is in a regime the propositions do not describe |
| A7 | Add an automated check that every number quoted in the prose matches the result files, and run it in the build | Claude | Prose and tables drifted apart once already |
| A8 | Human check of every proof | You | No proof has been read by a person. This cannot be delegated |

## B. Needed to get past review, not just desk rejection

| # | Task | Owner | Why |
|---|---|---|---|
| B1 | Broaden the evidence: a probit generator (the theory is probit, the benchmark is logit), at least two other response shapes including one whose optimum is above the historical mean, weaker leniency spread, lenient reps who are stronger sellers, a robust range that excludes the truth, a linear sorting mechanism | Claude | One generator family; several conclusions are specific to it |
| B2 | Real covariates or real data. Find out whether the Columbia CPRM auto-lending data can still be downloaded and under what terms; if yes, run the real-covariate check | Both | "All outcomes are simulated" is the weakest point of the experimental design |
| B3 | Run two or three recent methods on the benchmark: linear IV with weak-instrument-robust intervals, the GRF instrumental forest, Kallus and Zhou's robust policy, and Miao et al. if code exists | Claude | A benchmark paper with no baselines from the literature invites the "no methodological insight" desk rejection |
| B4 | Raise the statistical standard: paired differences with confidence intervals, stated denominators, 30 books in every table, and tables for the three statistics now quoted without one (first-stage strength under sorting, the abstention comparison, the share of falling curves) | Claude | Means and standard errors on heavy-tailed outcomes; some claims have no table |
| B5 | Reposition the introduction for JAIR: lead with shape constraints on models fitted to logged human decisions as a general problem, with pricing as the worked case | Both | Biggest desk-rejection risk is "known techniques without methodological insight", second is "better suited to a specialized venue" |
| B6 | Complete related work. The reviewer found about twenty relevant papers the draft does not cite. Closest: Bertsimas and Kallus on the limits of predictive approaches to pricing from observational data. Also the invalid-instrument and over-identification literature, shape restrictions in econometrics, and recent examiner-design guides | You, with Claude preparing summaries | Third desk-rejection risk; and Bertsimas and Kallus may overlap contribution 2 |

## C. Only the author can do these

| # | Task | Why |
|---|---|---|
| C1 | Decide what you will stand behind as your own contribution. JAIR requires core contributions to come from the authors. Most propositions, experiments and draft text here were produced with AI assistance. Work through each result until you could derive and defend it unaided, cut what you cannot, and rewrite the paper in your own words | This is the integrity question no tool resolves |
| C2 | Write the AI-use statement truthfully: what was AI-assisted (literature search, simulation code, proof drafting, text drafting), what you verified and how | Required by C1; also protects you if asked |
| C3 | Read the closest papers in full before the related-work claims are final: Karlinsky-Shichor and Netzer; Phillips, Simsek and van Ryzin; Bockel-Rickermann et al.; Miao et al.; Bertsimas and Kallus; Chyn, Frandsen and Leslie; Chan, Gentzkow and Yu; Ghoummaid and Shalit | The draft characterizes papers nobody on the project has read in full |
| C4 | Verify every bibliography entry against the source. Each entry in `refs.bib` records how far it was checked; most are "metadata" only | JAIR holds authors responsible for reference accuracy |
| C5 | Decide on an academic co-author. The review's proof findings and the venue-fit risk are both things a causal-inference or marketing-science academic would fix fastest | Open founder decision since the first design doc |
| C6 | Conflict-of-interest statement (you founded a company that sells discount guidance); name, affiliation, city, country | Placeholders in the draft |
| C7 | Choose the public repository and licence for code, results and the generator; then confirm the eight checklist answers that depend on it | Reproducibility checklist |

## D. Submission mechanics (last)

| # | Task | Owner |
|---|---|---|
| D1 | Describe the execution environment, seeds, the tree model's learning rate and constraint method in the paper | Claude |
| D2 | Clear every remaining TODO marker (19 at the time of writing) | Both |
| D3 | Second independent review after sections A to C; target Weak Accept or better | Claude |
| D4 | One outside human read for venue fit | You |
| D5 | JAIR's three required answers: why it matters (150 words), closest JAIR papers and how this differs (150 words), prior publication | You, from the drafts in the v2 design doc |
| D6 | Final build, checklist complete, source-code release form, submit | You |

## Suggested order

1. A1 first. If the correction's heavy tail is real and not a bug, contribution
   3 changes and the paper's story with it.
2. A2 to A7 in one working session each; A8 and C3 in parallel on your side.
3. C5 before B5 and B6: a co-author changes how those are done.
4. B1 to B4 are compute and code; they can run while you read.
5. C1 and C2 after the content has stopped moving, then section D.

## If the paper does not get there

The v2 design doc's stop conditions still apply. If A1 to A3 cannot be
repaired, the honest options are a JAIR research note on the monotone
constraint alone (Propositions 2 and 3 and experiment 1 are the most solid
part), or a different venue: INFORMS Journal on Data Science or TMLR.

## About the linked tools

- **Watermark removal:** the manuscript, bibliography, tables, design notes
  and PDF text were scanned for invisible and format-control characters. None
  were found. Nothing was removed.
- **Humanizer:** not applied. A plain-style edit for clarity was made
  (16 sentences). Rewriting text to defeat AI detection was not done; it would
  hide AI involvement from the journal without changing who produced the work.
  C1 and C2 are the actual remedy.
- **Review method:** the review followed the structure of the deer-flow
  academic-paper-review skill. The integrity gates described by the
  academic-research-skills pipeline (citation existence, claim and source
  alignment, figure and table fidelity, disclosure) map to tasks A7, C4, C2
  and B4 here.

## Status after the solver rerun and the council (2026-11-11, evening)

- **A1 is done.** Cause: the library logistic routine stopped early on the spline models. One converged solver is now used everywhere, with a regression test. The four spline-based experiments were rerun at 30 seeds and the tables in `paper/tables/` regenerated.
- **The manuscript prose about the spline experiments is now stale** against those tables (sections on the leniency control function, rep skill and non-random assignment). It has not been updated.
- **The council recommended stopping the JAIR full article**; see `2026-11-11-jair-paper-council-topic.md`. Until the founder decides, no further work on sections A to D of this list is planned.
