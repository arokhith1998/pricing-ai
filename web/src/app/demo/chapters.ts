// PK-119 (F20): storyboard for the 60-second audit demo. Times are seconds
// into pricekeel-audit-demo.mp4. Every figure shown is synthetic and the page
// says so. ADR-006: no margin wording except the code-owned label.
export const DEMO_VIDEO_SRC = "/demo/pricekeel-audit-demo.mp4";
export const DEMO_POSTER_SRC = "/demo/pricekeel-audit-demo-poster.png";
export const DEMO_DURATION = 60;
export const DEMO_SYNTHETIC_LABEL = "Synthetic sample data. No customer data, no real results.";

export type DemoChapter = { start: number; title: string; caption: string };

export const DEMO_CHAPTERS: readonly DemoChapter[] = [
  {
    start: 0,
    title: "Which customers cost more to serve than they pay?",
    caption: "Which customers cost more to serve than they pay? The audit answers it from your own exports.",
  },
  {
    start: 6,
    title: "Day 1: secure intake",
    caption:
      "Day 1: you send a billing export, a cost export and a key map: 31 accounts, 360 billing periods, 766 cost rows read, and 10 keys, declared by you. You also sign an upload declaration that the cost file is your own cost of serving.",
  },
  {
    start: 14,
    title: "Attribution you can audit",
    caption:
      "Direct attribution covers 70.7% of cost. The other 29.3% stays unallocated on its own line and is never spread across customers. Reconciliation passes.",
  },
  {
    start: 22,
    title: "Customer health table",
    caption:
      "Five of the 31 accounts shown. MA-01 and MA-02 cost more to serve than they pay in all 12 months. MA-04 sits near break-even.",
  },
  {
    start: 32,
    title: "Heavy users and break-even",
    caption:
      "MA-01 breaks even at 750,000 credits a month. The figure is per customer, with no pooled number.",
  },
  {
    start: 40,
    title: "The packaging fix",
    caption:
      "One recommended structure and two alternatives, with the revenue change per customer. We recommend, you decide, and we make no promise on the result.",
  },
  {
    start: 48,
    title: "After the audit: $2,500 a month",
    caption:
      "After the audit, for $2,500 a month we keep your per-customer contribution margin, customer-supplied cost basis view current on fresh exports. We re-measure at 60 to 90 days so you see what moved on your own numbers. It is a hand-run service, not a software login.",
  },
  {
    start: 56,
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
