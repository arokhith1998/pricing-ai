---
title: Bluehost Small Business AI Innovators Award (San Francisco), application answers
created: 2026-12-01
updated: 2026-12-01
tags: [award, gtm, application]
status: draft
source: founder instruction 2026-12-01; F20; data/synthetic/cost-export/answer-key.json
---

# Application answers (draft for founder review)

Every figure below is either a fact about the build or comes from the synthetic sample data.
Pricekeel has no customers and no revenue yet, and the answers say so.

**1. First name:** Adhithya (confirm)
**2. Last name:** Bhaskar (confirm)
**3. Email:** (founder to confirm which address)
**4. Business, website or app name:** Pricekeel
**5. Built with the Bluehost AI Builder?** No
**6. URL:** https://www.pricekeel.com/demo

**7. In one sentence: what do you do, and who is it for?**
Pricekeel runs a 14-day pricing audit that shows AI and usage-based software companies which customers cost more to serve than they pay, and the packaging that fixes it.

**8. What small business or customer problem do you solve?**
Small software companies that sell AI features pay for every model call and every gigabyte, but many still charge a flat fee or a price per seat. Their heaviest users can quietly cost more to serve than they pay, and nobody sees it, because the invoices live in Stripe and the costs live in the model provider and cloud bills. Pricekeel joins the two, customer by customer, shows which accounts lose money and where each one breaks even, and recommends a packaging change, such as a platform fee with included credits and a price per credit above the allowance.

**9. How are you building with AI? Which tools?**
I am a solo founder running an AI engineering team: Claude Code agents for engineering, review and QA, each change gated by an independent AI reviewer and green automated tests before a human merges it. The numbers come from a deterministic Python engine, never from the language model, so every figure traces to a formula. The site is Next.js on Vercel, the API is FastAPI on Render, data sits in Neon Postgres, and the demo was built and animated in Figma through its AI connector.

**10. What's the business impact? Use numbers where you can.**
Honestly: Pricekeel is pre-revenue, with no customers yet. Outreach to target companies started on 2026-11-11, and the offer is a 14-day audit at $7,500 fixed, then $2,500 a month to keep the view current. On our synthetic test book of 31 accounts and $425,399 of cost, the method placed every cost dollar, kept $124,446 of shared cost on its own line instead of spreading it, and found both planted money-losing accounts: one serving $36,000 of revenue at $96,000 of cost, the other $60,000 of revenue at $72,000 of cost. The product is backed by 1,140 automated tests.

**11. What's the most surprising thing you learned building with AI?**
AI is fastest when you hold it to the strictest checks. An AI reviewer rejected our audit spreadsheet design three times; one catch was a month rule that would have silently dropped every customer billed on the 29th to the 31st. We now verify that rule against our code on 720,000 date pairs, with zero mismatches.

**12. Link to a 60-second demo video or screenshots:**
https://www.pricekeel.com/demo/pricekeel-audit-demo.mp4 (the page https://www.pricekeel.com/demo plays it with chapters)

**13 to 16 (founder only):** registered for the SMB AI Builder Tour San Francisco; agree to the official rules; Bluehost may feature the project if selected; can attend in person on the event date. Tick only if each is true.
