// @vitest-environment jsdom
//
// PK-119 (F20): the /demo page and its player. Pins the storyboard constant,
// the captions, the synthetic label, the F20 subscription wording and the bans.
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { cleanup, fireEvent, render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import DemoPage, { metadata } from "@/app/demo/page";
import AuditDemoPlayer from "@/components/AuditDemoPlayer";
import { DEMO_CHAPTERS, DEMO_DURATION, DEMO_SYNTHETIC_LABEL, chapterIndexAt } from "@/app/demo/chapters";
import { AUDIT_FOLLOW_ON, FOLLOW_ON_PRICE_TEXT } from "@/lib/audit-offer";
import { BOOKING_LABEL, BOOKING_URL } from "@/lib/site-nav";
import { marginViolations, stringLiterals } from "./cost-basis-guard";

afterEach(cleanup);

const read = (f: string) => readFileSync(f, "utf8");
const FILES = [
  "src/app/demo/page.tsx",
  "src/app/demo/chapters.ts",
  "src/app/demo/video-text.ts",
  "src/components/AuditDemoPlayer.tsx",
  "src/lib/audit-offer.ts",
];
const FORBIDDEN = /autonomous|guarantee[sd]?\b|increase (your )?margins?|proven|testimonial|case stud/i;

describe("storyboard", () => {
  it("has the nine chapters at the agreed times, ordered and within 0..68", () => {
    expect(DEMO_CHAPTERS.map((c) => c.start)).toEqual([0, 6, 14, 22, 32, 40, 48, 56, 64]);
    expect(DEMO_CHAPTERS.map((c) => c.title)).toEqual([
      "Which customers cost more to serve than they pay?",
      "Day 0: validated intake",
      "Days 1 to 4: attribution you can audit",
      "Day 4: customer health table",
      "Day 5: heavy users and break-even",
      "Day 10: the packaging fix",
      "After the audit: $2,500 a month",
      "In development: connect once, see it every month",
      "Book a 20-minute call",
    ]);
    DEMO_CHAPTERS.forEach((c, i) => {
      expect(c.start).toBeGreaterThanOrEqual(0);
      expect(c.start).toBeLessThan(DEMO_DURATION);
      if (i > 0) expect(c.start).toBeGreaterThan(DEMO_CHAPTERS[i - 1].start);
    });
    expect(DEMO_DURATION).toBe(68);
  });

  it("every chapter has a caption, and the key facts are in them", () => {
    for (const c of DEMO_CHAPTERS) expect(c.caption.length).toBeGreaterThan(20);
    const all = DEMO_CHAPTERS.map((c) => c.caption).join(" ");
    for (const f of [
      "$425,398.50 = $300,952.24 attributed directly + $124,446.26 unallocated, kept on its own line",
      "15 rows excluded with reasons",
      "Reconciliation passes to the cent",
      "31 accounts, 360 billing periods",
      "766 cost rows read",
      "Five of the 31 accounts shown",
      "10 keys, declared by you",
      "MA-01",
      "MA-02",
      "MA-04",
      "750,000 credits a month",
      "No promised result: a change is only stated after a measured re-run on your numbers.",
      "Hand-run on your exports today; API connection and dashboard in development",
      "In development, not yet available",
      "No audit-fee credit on the first two audits",
    ]) {
      expect(all).toContain(f);
    }
  });

  it("maps time to the active chapter", () => {
    expect(chapterIndexAt(0)).toBe(0);
    expect(chapterIndexAt(5.9)).toBe(0);
    expect(chapterIndexAt(6)).toBe(1);
    expect(chapterIndexAt(47)).toBe(5);
    expect(chapterIndexAt(59)).toBe(7);
    expect(chapterIndexAt(63.9)).toBe(7);
    expect(chapterIndexAt(64)).toBe(8);
  });
});

describe("/demo page", () => {
  it("has the title, one h1, the synthetic label, the transcript and the CTA", () => {
    expect(metadata.title).toBe("See how the audit works");
    const { container } = render(createElement(DemoPage));
    const t = container.textContent ?? "";
    expect(container.querySelectorAll("h1")).toHaveLength(1);
    expect(container.querySelector("h1")?.textContent).toBe("See how the audit works");
    expect(container.querySelector('[data-testid="synthetic-label"]')?.textContent).toBe(
      "Synthetic sample data. No customer data, no real results.",
    );
    expect(DEMO_SYNTHETIC_LABEL).toBe("Synthetic sample data. No customer data, no real results.");
    // Shown once on the page (above the player), not repeated on the player.
    expect(t.split("Synthetic sample data.").length - 1).toBe(1);
    expect(container.querySelectorAll('[data-testid="transcript"] li')).toHaveLength(9);
    const cta = [...container.querySelectorAll("main a")].filter((a) => a.className.includes("bg-teal"));
    expect(cta).toHaveLength(1);
    expect(cta[0].textContent).toBe(BOOKING_LABEL);
    expect(cta[0].getAttribute("href")).toBe(BOOKING_URL);
    expect(t).toContain("The 14-day audit, $7,500 fixed");
  });

  it("carries the F20 subscription wording", () => {
    const { container } = render(createElement(DemoPage));
    const sub = container.querySelector('[data-testid="subscription-block"]')?.textContent ?? "";
    expect(sub).toContain(`After the audit, ${FOLLOW_ON_PRICE_TEXT} a month`);
    expect(sub).toContain("$2,500 a month");
    expect(sub).toContain("per-customer view of revenue less cost to serve current on fresh exports");
    expect(sub).toContain("re-measure at 60 to 90 days");
    expect(sub).toContain("what moved on your own numbers");
    expect(sub).toContain("hand-run on your exports today; API connection and dashboard in development");
    expect(sub).not.toContain("software login");
    expect(sub).toContain("no audit-fee credit on the first two audits");
  });

  it("has no em dash, forbidden word or ADR-006 violation in rendered text or source", () => {
    const { container } = render(createElement(DemoPage));
    const t = container.textContent ?? "";
    expect(t).not.toContain("—");
    expect(t).not.toMatch(FORBIDDEN);
    expect(marginViolations(t)).toEqual([]);
    for (const f of FILES) {
      const src = read(f);
      expect(src, f).not.toContain("—");
      for (const lit of stringLiterals(src)) {
        expect(lit, `${f}: ${lit}`).not.toMatch(FORBIDDEN);
        expect(marginViolations(lit), `${f}: ${lit}`).toEqual([]);
      }
    }
  });
});

describe("player", () => {
  it("renders the chapter rail, marks the first chapter active and does not repeat the label on the stage", () => {
    const { container } = render(createElement(AuditDemoPlayer));
    const items = container.querySelectorAll('ol[aria-label="Chapters"] button');
    expect(items).toHaveLength(9);
    expect(items[0].getAttribute("aria-current")).toBe("step");
    expect(items[1].getAttribute("aria-current")).toBeNull();
    // The page shows the label once above the player; the video shows it on its opening scene.
    expect(container.textContent).not.toContain(DEMO_SYNTHETIC_LABEL);
    expect(container.querySelector("video")?.getAttribute("src")).toBe("/demo/pricekeel-audit-demo.mp4");
    expect(container.querySelector("video")?.getAttribute("poster")).toBe("/demo/pricekeel-audit-demo-poster.png");
  });

  it("seeks on chapter click and follows playback time", () => {
    const { container } = render(createElement(AuditDemoPlayer));
    const video = container.querySelector("video") as HTMLVideoElement;
    video.play = () => Promise.resolve();
    const items = container.querySelectorAll('ol[aria-label="Chapters"] button');
    fireEvent.click(items[3]);
    expect(video.currentTime).toBe(22);
    expect(items[3].getAttribute("aria-current")).toBe("step");
    video.currentTime = 41;
    fireEvent.timeUpdate(video);
    expect(items[5].getAttribute("aria-current")).toBe("step");
  });

  it("supports keyboard seeking on the stage", () => {
    const { container } = render(createElement(AuditDemoPlayer));
    const video = container.querySelector("video") as HTMLVideoElement;
    const stage = container.querySelector('[data-testid="demo-stage"]') as HTMLElement;
    expect(stage.getAttribute("tabindex")).toBe("0");
    fireEvent.keyDown(stage, { key: "ArrowDown" });
    expect(video.currentTime).toBe(6);
    fireEvent.keyDown(stage, { key: "ArrowRight" });
    expect(video.currentTime).toBe(11);
  });
});

describe("player behaviour", () => {
  it("shows the caption below the stage, not inside it, not announced during playback (transcript carries it)", () => {
    const { container } = render(createElement(AuditDemoPlayer));
    const stage = container.querySelector('[data-testid="demo-stage"]') as HTMLElement;
    const cap = container.querySelector('[data-testid="demo-caption"]') as HTMLElement;
    expect(stage.contains(cap)).toBe(false);
    expect(cap.getAttribute("aria-live")).toBe("off");
    expect(cap.textContent).toBe(DEMO_CHAPTERS[0].caption);
  });

  it("has no mute control and ignores the m key and modified keys", () => {
    const { container } = render(createElement(AuditDemoPlayer));
    const video = container.querySelector("video") as HTMLVideoElement;
    const stage = container.querySelector('[data-testid="demo-stage"]') as HTMLElement;
    expect(container.textContent).not.toMatch(/Unmute|Mute/);
    fireEvent.keyDown(stage, { key: "ArrowRight", ctrlKey: true });
    fireEvent.keyDown(stage, { key: "ArrowRight", metaKey: true });
    fireEvent.keyDown(stage, { key: "ArrowRight", altKey: true });
    expect(video.currentTime).toBe(0);
  });

  it("does not autoplay under prefers-reduced-motion and does when it is not set", () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, "play").mockImplementation(() => Promise.resolve());
    const mm = (matches: boolean) =>
      Object.defineProperty(window, "matchMedia", {
        configurable: true,
        writable: true,
        value: () => ({ matches }),
      });
    mm(true);
    render(createElement(AuditDemoPlayer));
    expect(play).not.toHaveBeenCalled();
    cleanup();
    mm(false);
    render(createElement(AuditDemoPlayer));
    expect(play).toHaveBeenCalledTimes(1);
    play.mockRestore();
    // @ts-expect-error restore the jsdom default of no matchMedia
    delete window.matchMedia;
  });

  it("shows the error fallback when the video fails", () => {
    const { container } = render(createElement(AuditDemoPlayer));
    fireEvent.error(container.querySelector("video") as HTMLVideoElement);
    expect(container.querySelector('[data-testid="demo-error"]')?.textContent).toContain("not available");
    expect(container.querySelector('button[aria-label="Play the demo"]')).toBeNull();
  });

  it("moves focus to the stage when the big play button starts playback", () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, "play").mockImplementation(() => Promise.resolve());
    const { container } = render(createElement(AuditDemoPlayer));
    fireEvent.click(container.querySelector('button[aria-label="Play the demo"]') as HTMLElement);
    expect(document.activeElement).toBe(container.querySelector('[data-testid="demo-stage"]'));
    play.mockRestore();
  });
});

describe("F21 and the in-development chapter", () => {
  it("badges only the in-development chapter in the rail", () => {
    const { container } = render(createElement(AuditDemoPlayer));
    const badges = container.querySelectorAll('[data-testid="in-development-badge"]');
    expect(badges).toHaveLength(1);
    expect(badges[0].textContent).toBe("In development");
    expect(badges[0].closest("button")?.textContent).toContain("In development: connect once, see it every month");
  });

  it("states the F21 wording on /audit and /demo and never says software login", () => {
    expect(AUDIT_FOLLOW_ON).toContain("Hand-run on your exports today; API connection and dashboard in development.");
    expect(AUDIT_FOLLOW_ON).toContain("$2,500 a month");
    expect(AUDIT_FOLLOW_ON).toContain("60 to 90 days");
    expect(AUDIT_FOLLOW_ON).toContain("No audit-fee credit on the first two audits");
    const { container } = render(createElement(DemoPage));
    expect(container.textContent).not.toContain("software login");
    expect(AUDIT_FOLLOW_ON).not.toContain("software login");
    for (const f of ["src/app/demo/chapters.ts", "src/app/demo/page.tsx", "src/app/demo/video-text.ts", "src/lib/audit-offer.ts"]) {
      expect(read(f), f).not.toContain("software login");
    }
  });

  it("the in-development caption is exact in substance", () => {
    const cap = DEMO_CHAPTERS[7].caption;
    expect(cap.startsWith("In development, not yet available:")).toBe(true);
    for (const f of ["read-only Stripe or Chargebee key", "Neon Postgres in the United States, encrypted at rest", "never joins a benchmark", "Shown on synthetic data."]) {
      expect(cap).toContain(f);
    }
  });
});
