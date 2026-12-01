import AuditDemoPlayer from "@/components/AuditDemoPlayer";
import { Button, Eyebrow, PageHeader, Section } from "@/components/ui";
import { pageMetadata } from "@/lib/page-metadata";
import { AUDIT_DAYS, AUDIT_PRICE, FOLLOW_ON_PRICE_TEXT } from "@/lib/audit-offer";
import { BOOKING_LABEL, BOOKING_URL } from "@/lib/site-nav";
import { DEMO_CHAPTERS, DEMO_SYNTHETIC_LABEL } from "./chapters";

// PK-119 (F20): a recorded walkthrough of the audit and the follow-on
// subscription. Every figure is synthetic and the page says so, always visible.
export const dynamic = "force-static";
export const metadata = pageMetadata({
  title: "See how the audit works",
  description:
    "A short walkthrough of the 14-day pricing audit and the follow-on subscription, on synthetic sample data.",
  path: "/demo",
});

// F20 wording, from the runbook's Day 14 close.
const AUDIT_BLOCK = {
  title: `The ${AUDIT_DAYS}-day audit, ${AUDIT_PRICE} fixed`,
  body: `You send billing and cost exports. In ${AUDIT_DAYS} days you get which customers and plans cost more to serve than they pay, the usage level where each stops covering its cost, and one recommended packaging structure with two alternatives. We recommend, you decide.`,
};
const SUBSCRIPTION_BLOCK = {
  title: `After the audit, ${FOLLOW_ON_PRICE_TEXT} a month`,
  body: "We keep your per-customer view of revenue less cost to serve current on fresh exports, and re-measure at 60 to 90 days so you see what moved on your own numbers. It is hand-run on your exports today; API connection and dashboard in development. There is no audit-fee credit on the first two audits, and we promise no outcome.",
};

export default function DemoPage() {
  return (
    <main id="main" tabIndex={-1} className="outline-none">
      <Section>
        <PageHeader title="See how the audit works" />
        <p className="pk-small m-0 mt-3 inline-block rounded-full border border-control px-3 py-1 text-fg" data-testid="synthetic-label">
          {DEMO_SYNTHETIC_LABEL}
        </p>
        <div className="mt-6">
          <AuditDemoPlayer />
        </div>
      </Section>

      <Section band="band" labelledBy="transcript-h">
        <Eyebrow>Transcript</Eyebrow>
        <h2 id="transcript-h" className="pk-h2 m-0 mt-2">
          What the video shows.
        </h2>
        <ol className="pk-body mt-6 max-w-prose list-none space-y-4 p-0" data-testid="transcript">
          {DEMO_CHAPTERS.map((c) => (
            <li key={c.start}>
              <span className="pk-mono text-muted">{c.start} s</span>{" "}
              <span className="font-medium text-fg">{c.title}</span>
              <p className="m-0 mt-1 text-muted">{c.caption}</p>
            </li>
          ))}
        </ol>
      </Section>

      <Section labelledBy="offer-h">
        <Eyebrow>The offer</Eyebrow>
        <h2 id="offer-h" className="sr-only">
          The audit and the follow-on
        </h2>
        <div className="grid gap-6 md:grid-cols-2">
          <div data-testid="audit-block">
            <h3 className="pk-h3 m-0">{AUDIT_BLOCK.title}</h3>
            <p className="pk-body mt-3 text-muted">{AUDIT_BLOCK.body}</p>
          </div>
          <div data-testid="subscription-block">
            <h3 className="pk-h3 m-0">{SUBSCRIPTION_BLOCK.title}</h3>
            <p className="pk-body mt-3 text-muted">{SUBSCRIPTION_BLOCK.body}</p>
          </div>
        </div>
      </Section>

      <Section band="spotlight" width="prose" className="text-center">
        <p className="pk-body m-0 mx-auto max-w-[56ch]">
          A conversation needs no data and no access.
        </p>
        <div className="mt-6 flex justify-center">
          <Button href={BOOKING_URL} size="lg">
            {BOOKING_LABEL}
          </Button>
        </div>
      </Section>
    </main>
  );
}
