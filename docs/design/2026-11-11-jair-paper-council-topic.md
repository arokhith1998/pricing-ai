---
title: JAIR paper, council review of topic, scope and venue
created: 2026-11-11
updated: 2026-11-11
tags: [research, jair, council, decision]
status: draft
source: https://github.com/aiwithremy/claude-skills-llm-council
---

# Council verdict: what to do with the discount-causality paper

Method: the LLM-council skill. Five advisors answered independently, five
reviewers judged the answers with the advisors' identities hidden, and the
session acted as chairman. The advisors ran on the session's model; the
reviewers ran on a different model after a usage limit. The verdict is advice
for the founder, who decides.

## Two corrections to the facts the council was given

Both were found by checking the reviewers' blind-spot questions against the
result files after the council ran.

1. **"The shipped model recommends 5% where 8.6% is best" overstated the
   product gap.** That figure is the product's model configuration scored on
   an unrestricted 0 to 40% sweep by a research script. Under the rule the
   product actually uses (recommendations clipped to the discounts the
   segment has received) the same model recommends 6.4% where 9.0% is best
   and loses about 1.8% of revenue on a 20,000-deal synthetic book, 2.5% on a
   2,000-deal book. The product also never adds discount to a deal, which the
   research script does not reproduce. It is worth a ticket. It is not a
   reason to delay pitches.
2. **It does not depend on the solver defect.** The defect affected the
   spline models only. The tree-model results, including this one and the
   monotone-constraint result, are unaffected. They do all depend on one
   synthetic generator.

The rerun with the corrected solver finished while the council ran. The
instrument claim survives in a weaker form: on a typical 20,000-deal book the
correction is close to the oracle (median loss 0.2 to 0.4% against 0.1 to
0.2%), but about 2 to 6% of books lose more than 5%, and at 2,000 deals it is
worse than no correction when weak deals get the discounts.

## Where the council agrees

Four of five advisors, and all five reviewers in their choice of strongest
answer, agree on these:

- **Stop the JAIR full article.** The buyers the founder needs to convince do
  not read JAIR, and a review cycle of many months delivers nothing before
  ten pitches.
- **Submitting unverified, AI-generated work under the founder's name is a
  credibility risk, not an asset.** Nothing should be published anywhere
  until the founder has personally verified it.
- **Finish the rerun to learn what is true, then decide.** Done; see above.
- **Treat the product finding as a product ticket,** separate from the paper.
- **Spend the weekly hours on the ten pitches.**

The Executor priced the options: 150 to 250 hours for a full article (30 to
45 weeks at the founder's pace), 40 to 60 for a research note, 20 to 25 for
an arXiv report with posts. Those are its estimates, not measurements.

## Where the council clashes

- **Keep investing or stop.** The Expansionist says the topic is bigger than
  a paper: publish the generator as a benchmark, post an arXiv report and a
  blog series, and use the pitches to recruit a design partner and a
  co-author. Every reviewer named this answer as having the biggest blind
  spot, for ignoring the authorship problem, the hours and the unverified
  results.
- **An arXiv report now or later.** The Executor says do the cheapest version
  now, capped at 20 to 25 hours over four weeks. The First Principles advisor
  and the Contrarian say hold it back as an optional later step. The Outsider
  says plain-language posts only, labelled as simulation.
- **The research note.** The Executor and the Contrarian reject it for now.
  Nobody argued for it.

## Blind spots the reviewers caught

- **Is the product gap real?** Nobody asked whether the 5% figure came from
  the product's own code path. It did not; see correction 1.
- **Disclosure.** A public report saying the founder's own model
  under-recommends would be readable by a prospect's data scientist before
  the pitch. Nobody addressed what to publish, how to frame it, or what an
  AI-use statement must say.
- **Test the findings on buyers.** The pitches are a chance to ask whether
  deals are routed to reps by hidden quality and whether reps differ in
  skill, which are the two things the paper's third claim turns on.
- **A no-data version for prospects.** A buyer's data scientist will ask
  whether any of this shows up in their own deal book. A checklist they can
  run on their own export, or an aggregates-only test such as win rates by
  rep-leniency tier, would answer that. The direction diagnostic built for
  the paper is close to this.
- **Does the pitch depend on the paper at all?** Nobody asked.
- **Can results from one self-designed generator be called results about
  negotiated pricing?** The independent review made the same point.

## The recommendation

1. **Stop the JAIR full article.** The readiness list's sections B and D, and
   most of A, no longer need doing.
2. **Do not publish anything yet.** Not a research note, not an arXiv report.
   Revisit only after the founder has verified one result personally, and
   ideally when a design partner or an academic co-author is involved.
3. **Keep what is useful for the product and the pitch:**
   - a ticket to examine the win model's under-reading under the product's
     own recommendation rule;
   - a ticket on the monotone constraint, for the same check;
   - the direction diagnostic and the routing and skill questions, turned
     into a short buyer-facing checklist;
   - three or four discovery questions for the ten pitches.
4. **Keep the research code and notes as they are.** They are committed and
   cost nothing to hold. If a co-author or real data appears, the monotone
   constraint result is the part most worth returning to.

This reverses the plan the session helped build over the same day. The
reasons are the ones the council gave, and they were visible earlier: ADR-008
puts pitching first, the paper was always a side asset, and the authorship
problem was flagged at every step without being resolved.

## The one thing to do first

Check the under-reading on the product's real recommendation path
(`pricing.model.recommend_discount`, with its cohort clip and its
never-add-discount rule) so the founder knows what is true about the product
before the next pitch. That is an hour or two of session work and none of
the founder's.

## Still requested and not yet done

The founder asked for a council review of the paper's content and an
independent re-review once the paper is final. Under this recommendation
there is no final paper to review. If the founder decides to continue with a
smaller artifact, both reviews apply to that instead.

---

# Appendix: the reviewers' answers in brief

All five reviewers named Response A (the Executor) strongest, for pricing the
options in hours and sequencing the work behind the rerun. All five named
Response C (the Expansionist) as having the biggest blind spot.

What all five advisors missed, by reviewer vantage point:
- **General:** whether the product gap is real or an artifact of the same
  generator or solver, and what a prospect would do with synthetic findings.
- **Journal editor:** disclosure of the product finding in a public report
  before the pitches; whether any prospect would value the paper.
- **Investor:** using the ten pitches to test the findings on real buyers.
- **Pricing buyer:** a version of the claims a prospect can check on their
  own deal book without sharing data.
- **Research integrity:** what must be disclosed about AI-generated work and
  where; whether one self-designed generator supports claims about pricing.

# Appendix: the question, facts and five anonymous answers

Key to the letters: A is the Executor, B the Outsider, C the Expansionist,
D the Contrarian, E the First Principles Thinker.

## Council question

What should the founder do with this research paper: is the topic right, is the scope right, is the venue right, and should they keep investing in it?

Facts given to every advisor:
- Pre-seed, solo B2B pricing-software startup. First priority: pitching ten prospective customers. The paper is meant as a credibility asset. No academic co-author. About 5 to 6 hours a week. The project so far took one day.
- Paper: "When Does Causal Correction Help Discount Recommendation? Confounded Discounts in Negotiated Pricing", targeted at the Journal of Artificial Intelligence Research (JAIR) as an analysis plus open benchmark, not a new method.
- Claims: (1) a monotone constraint on the win model changes the fitted curve but not the recommended discount, and can cost revenue; (2) which direction of confounding hurts depends on model capacity, and an under-fitted model loses about 9% with no confounding; (3) a salesperson-leniency instrument works with random assignment on large books and is worse than nothing when lenient reps differ in skill or deals are routed on hidden quality, undetectably in a stylized model.
- Evidence is entirely synthetic, from one generator family. No customer data may be used.
- A mock referee report: Weak Reject as written; novelty 2 of 5; desk-rejection risks "known techniques without methodological insight" and "better suited to a specialized venue"; closest prior work Bertsimas and Kallus.
- A defect was found today: one family of results came from an optimizer that had not converged; a rerun is in progress and the main positive claim may not survive.
- Almost all propositions, simulations and text were AI-generated. JAIR requires core contributions from the authors. The founder has not checked the proofs or read the closest papers.
- Options: (a) JAIR full article; (b) short JAIR research note on the monotone-constraint result; (c) another venue (INFORMS Journal on Data Science, TMLR, or arXiv report plus blog posts); (d) drop the academic route and use the findings in product and marketing. By-product: on a synthetic unconfounded book the startup's shipped model recommends about 5% discount where about 8.6% is best.

## Five anonymous responses

### Response A

Kill option (a). The JAIR full-article task list is, by my estimate, 150 to 250 hours: new generators, two or three literature baselines, eight papers read in full, every proof hand-checked, a full rewrite in the founder's own words. At 5 to 6 hours a week that is 30 to 45 weeks before submission, then a review cycle of many months, with a mock verdict of Weak Reject and a live desk-rejection risk. The credibility asset would arrive long after the ten pitches it is meant to support. The authorship rule alone forces the rewrite and proof check, so there is no cheap version of (a).

Option (b) is also wrong for now: a JAIR note still needs the proof verified, the prior work read, and the rewrite. Call it 40 to 60 hours for one result.

Do (c) in its cheapest form, feeding (d): an arXiv technical report plus two or three blog posts. Budget 20 to 25 hours total, hard cap, four weeks.

Sequence:
1. Wait for the rerun to finish (0 founder hours). Do not write anything until it lands.
2. Cut every claim that depends on the unconverged optimizer unless it survives. Keep claim 1 (monotone constraint) and claim 2 (under-fitting costs about 9%) as the spine.
3. Founder hand-checks the one monotone-constraint proposition and reads Bertsimas and Kallus. About 6 hours.
4. Rewrite to a 10 to 12 page report in own words with an AI-use statement. About 10 hours.
5. Post to arXiv, publish the repo, write the posts. About 6 hours.

Separately and first in product terms: the shipped model recommending 5% where 8.6% is best is a product bug ticket, not a paper finding. Open it today.

First concrete step, this week: block the paper at 2 hours, spend the rest on pitches, and decide scope only when the rerun result is in hand. Revisit a journal only if a prospect or an academic co-author asks for it.

### Response B

The most informative fact is that the stated first priority is pitching ten customers and this paper is something else. A "credibility asset" only works if the people you want credibility with read that journal. Does a finance or sales leader at a software company read JAIR? I doubt it, and nobody here has claimed they do.

Three things sound to me like jargon covering a weak point. "Analysis plus open benchmark, not a new method" reads as "we have nothing new", and the mock referee said exactly that with novelty 2 of 5. "Open benchmark" means data the founder made up with one generator, so the paper tests the founder's own assumptions against themselves. And "near-oracle on large books" is the one positive headline, and it came from a calculation that had not finished properly.

The authorship problem is not a detail. The founder has not checked the proofs or read the closest prior paper, the journal requires the core contributions to be the authors' own, and an AI wrote nearly all of it in one day. Submitting that under your name is a reputational risk, the opposite of credibility. If a referee asks a question about Proposition 2, who answers?

What I do understand immediately, with no training, is this: your own shipped product recommends 5% discount where 8.6% is best, and a common industry fix can cost revenue. Those are things a customer would care about, and the first is a bug to fix before pitching anyone.

So: stop the journal route, option (d). Finish the rerun only to learn what is true. Fix the product. Turn the one or two findings that survive into plain-language posts, clearly labelled as simulation, and personally verify every claim you publish. Spend the 5 to 6 hours on the ten pitches.

### Response C

The topic is right, and it is bigger than a paper. One day of work produced three things a buyer of discount guidance has never been told plainly: the monotone fix most vendors lean on does not move the recommendation, an under-fitted win model costs about 9% of revenue with no confounding at all, and the rep-leniency instrument can be worse than doing nothing in ways the data cannot reveal. That is a category-defining point of view for a pricing-decision system of record. Own it.

The scope is too narrow in ambition and too wide in format. Stop treating this as one JAIR article. Treat it as a platform with four outputs. First, the open benchmark: publish the generator as the standard test bed for confounded negotiated pricing. Benchmarks get cited and reused far longer than analyses, and whoever names the benchmark frames the field. Second, an arXiv technical report plus a blog series, live in weeks, which is the credibility asset the ten pitches need now. Third, the product: the 5% versus 8.6% gap is a roadmap item and a sales diagnostic, "we tested our own model and here is what we fixed." Fourth, the undetectability result becomes the pitch for the whole product thesis: humans in the loop and governance, because no model can self-certify.

Venue: arXiv first, then INFORMS Journal on Data Science or TMLR for the monotone result as a tight note once the rerun lands and the founder has personally verified the proofs. If the near-oracle claim dies in the rerun, the paper gets sharper: "no cheap correction is safe" is a stronger headline.

Keep investing, at the 5 to 6 hours, and spend the pitches recruiting what the paper lacks: a design partner whose aggregates validate it, and an academic co-author drawn in by the benchmark. That turns a synthetic study into the founding paper of the company.

### Response D

Stop the journal route now. This paper is a one-day artifact that is already failing on four independent fronts, and any one of them is enough to kill it.

First, the evidence. Everything comes from one synthetic generator family the author designed. A referee will say the results are properties of the simulator, not of negotiated pricing, and they will be right. No customer data can ever fix this, so the weakness is permanent.

Second, the results are not stable. An unconverged optimizer produced one family of findings, and the only positive claim may vanish in the rerun. What remains is "common fixes do not help, and the alternative fails undetectably." That is a negative result on toy data, which Bertsimas and Kallus readers will consider known.

Third, authorship. JAIR requires core contributions from the authors. The founder has not checked the proofs or read the closest papers. Submitting is not a credibility asset, it is a credibility liability: one wrong proposition under the founder's name, discoverable by any prospect's data scientist, costs more than no paper.

Fourth, the audience is wrong. Buyers at $10M to $100M ARR SaaS companies are finance and RevOps leaders. None of them read JAIR. A 6 to 12 month review cycle delivers nothing before the ten pitches. And 5 to 6 hours a week from a solo founder with no co-author will not survive a major revision.

The short note (b) and the alternate journals (c) inherit every one of these problems at smaller scale.

The by-product is the real alarm: the shipped model recommends 5% where 8.6% is optimal. Even that is only a synthetic result, but it concerns the product you are about to pitch. Fix or explain that before anything else.

Do (d). At most, post an arXiv report later, after the rerun and after the founder has personally verified every proof. Spend the hours on the ten pitches.

### Response E

The question assumes the paper is the thing to optimise. It is not. Start from the goal: ten prospects must believe this founder understands their discounting problem better than they do. Ask what a VP of Finance or RevOps at a $10M to $100M SaaS company takes as proof of that. A JAIR citation is not it. They have never heard of JAIR, they will not wait 6 to 12 months for review, and they trust a diagnosis of their own deal book far more than a theorem about a simulator.

So the venue is wrong, because the audience is wrong. The scope is wrong, because it was sized to fill a journal article instead of to answer a buyer's question. The topic is right, but as product knowledge, not as scholarship: "the standard fix for confounded discounts does not change the recommendation, and the fashionable instrument can make it worse" is a sharp sales argument and a design constraint.

Now apply the second basic fact: credibility comes from claims you can personally defend. The founder has not checked the proofs, has not read Bertsimas and Kallus, has one result family from an unconverged optimizer, and did not author the core contributions. Submitting that anywhere peer reviewed creates reputational risk, the opposite of the asset wanted. One day of sunk cost is nothing; do not let it buy months.

Do this instead. Stop the journal route today (option d, with the arXiv piece of c held back as an optional later step). Finish the rerun only because the product depends on it. Fix the shipped model's 5% versus 8.6% gap first, since that is a defect in what you sell. Personally verify the monotone-constraint result, then publish it as one plain technical note with open code. Spend the 5 to 6 hours a week on the ten pitches. Revisit a paper only when a design partner supplies real data and a co-author.
