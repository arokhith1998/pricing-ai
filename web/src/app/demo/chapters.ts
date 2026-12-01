import { AUDIT_DAYS, FOLLOW_ON_PRICE_TEXT } from "@/lib/audit-offer";

// PK-119 (F20): storyboard for the 68-second audit demo. Times are seconds
// into pricekeel-audit-demo.mp4. Every figure shown is synthetic and the page
// says so. ADR-006: no margin wording except the code-owned label.
export const DEMO_VIDEO_SRC = "/demo/pricekeel-audit-demo.mp4";
export const DEMO_POSTER_SRC = "/demo/pricekeel-audit-demo-poster.png";
export const DEMO_DURATION = 68;
export const DEMO_SYNTHETIC_LABEL = "Synthetic sample data. No customer data, no real results.";

export type DemoChapter = { start: number; title: string; caption: string; inDevelopment?: boolean };

export const DEMO_CHAPTERS: readonly DemoChapter[] = [
  {
    start: 0,
    title: "Which customers cost more to serve than they pay?",
    caption: `Which customers cost more to serve than they pay? A ${AUDIT_DAYS}-day audit answers it from your own exports.`,
  },
  {
    start: 6,
    title: "Day 0: validated intake",
    caption:
      "Billing export: 31 accounts, 360 billing periods. Cost export: 766 cost rows read. Key map: 10 keys, declared by you. You also sign an upload declaration that the cost file is your own cost of serving.",
  },
  {
    start: 14,
    title: "Days 1 to 4: attribution you can audit",
    caption:
      "Cost after hygiene $425,398.50 = $300,952.24 attributed directly + $124,446.26 unallocated, kept on its own line. 15 rows excluded with reasons. Reconciliation passes to the cent.",
  },
  {
    start: 22,
    title: "Day 4: customer health table",
    caption:
      "Five of the 31 accounts shown. MA-01 and MA-02 cost more to serve than they pay in all 12 months. MA-04 sits near break-even.",
  },
  {
    start: 32,
    title: "Day 5: heavy users and break-even",
    caption:
      "MA-01 breaks even at 750,000 credits a month. The figure is per customer, with no pooled number.",
  },
  {
    start: 40,
    title: "Day 10: the packaging fix",
    caption:
      "One recommended structure and two alternatives, with the revenue change per customer. We recommend, you decide. No promised result: a change is only stated after a measured re-run on your numbers.",
  },
  {
    start: 48,
    title: `After the audit: ${FOLLOW_ON_PRICE_TEXT} a month`,
    caption: `After the audit, ${FOLLOW_ON_PRICE_TEXT} a month keeps your per-customer view of revenue less cost to serve current on fresh exports. We re-measure at 60 to 90 days so you see what moved on your own numbers. Hand-run on your exports today; API connection and dashboard in development. No audit-fee credit on the first two audits.`,
  },
  {
    start: 56,
    title: "In development: connect once, see it every month",
    inDevelopment: true,
    caption:
      "In development, not yet available: connect once with a read-only Stripe or Chargebee key plus your model-provider cost export. Your data stays in your own tenant, in Neon Postgres in the United States, encrypted at rest, and your cost data never joins a benchmark. A monthly dashboard shows revenue less cost to serve, per customer. Shown on synthetic data.",
  },
  {
    start: 64,
    title: "Book a 20-minute call",
    caption: "Book a 20-minute call. No data, no access, no preparation.",
  },
];

export function chapterIndexAt(seconds: number): number {
  let idx = 0;
  DEMO_CHAPTERS.forEach((c, i) => {
    if (seconds >= c.start) idx = i;
  });
  return idx;
}

export function formatTime(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
