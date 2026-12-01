// @vitest-environment jsdom
//
// PK-119 (F20): the /demo page and its player. Pins the storyboard constant,
// the captions, the synthetic label, the F20 subscription wording and the bans.
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { cleanup, fireEvent, render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import DemoPage, { metadata } from "@/app/demo/page";
import AuditDemoPlayer from "@/components/AuditDemoPlayer";
import { DEMO_CHAPTERS, DEMO_DURATION, DEMO_SYNTHETIC_LABEL, chapterIndexAt } from "@/app/demo/chapters";
import { BOOKING_LABEL, BOOKING_URL } from "@/lib/site-nav";
import { marginViolations, stringLiterals } from "./cost-basis-guard";

afterEach(cleanup);

const read = (f: string) => readFileSync(f, "utf8");
const FILES = ["src/app/demo/page.tsx", "src/app/demo/chapters.ts", "src/components/AuditDemoPlayer.tsx"];
const FORBIDDEN = /autonomous|guarantee[sd]?\b|increase (your )?margins?|proven|testimonial|case stud/i;

describe("storyboard", () => {
  it("has the eight chapters at the agreed times, ordered and within 0..60", () => {
    expect(DEMO_CHAPTERS.map((c) => c.start)).toEqual([0, 6, 14, 22, 32, 40, 48, 56]);
    expect(DEMO_CHAPTERS.map((c) => c.title)).toEqual([
      "Which customers cost more to serve than they pay?",
      "Day 1: secure intake",
      "Attribution you can audit",
      "Customer health table",
      "Heavy users and break-even",
      "The packaging fix",
      "After the audit: $2,500 a month",
      "Book a 20-minute call",
    ]);
    DEMO_CHAPTERS.forEach((c, i) => {
      expect(c.start).toBeGreaterThanOrEqual(0);
      expect(c.start).toBeLessThan(DEMO_DURATION);
      if (i > 0) expect(c.start).toBeGreaterThan(DEMO_CHAPTERS[i - 1].start);
    });
    expect(DEMO_DURATION).toBe(60);
  });

  it("every chapter has a caption, and the key facts are in them", () => {
    for (const c of DEMO_CHAPTERS) expect(c.caption.length).toBeGreaterThan(20);
    const all = DEMO_CHAPTERS.map((c) => c.caption).join(" ");
    for (const f of ["70.7%", "29.3%", "never spread", "MA-01", "MA-02", "MA-04", "750,000 credits a month", "hand-run service, not a software login"]) {
      expect(all.replace("is never spread across customers", "never spread")).toContain(f);
    }
  });

  it("maps time to the active chapter", () => {
    expect(chapterIndexAt(0)).toBe(0);
    expect(chapterIndexAt(5.9)).toBe(0);
    expect(chapterIndexAt(6)).toBe(1);
    expect(chapterIndexAt(47)).toBe(5);
    expect(chapterIndexAt(59)).toBe(7);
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
    expect(container.querySelectorAll('[data-testid="transcript"] li')).toHaveLength(8);
    const cta = [...container.querySelectorAll("main a")].filter((a) => a.className.includes("bg-teal"));
    expect(cta).toHaveLength(1);
    expect(cta[0].textContent).toBe(BOOKING_LABEL);
    expect(cta[0].getAttribute("href")).toBe(BOOKING_URL);
    expect(t).toContain("The 14-day audit, $7,500 fixed");
  });

  it("carries the F20 subscription wording", () => {
    const { container } = render(createElement(DemoPage));
    const sub = container.querySelector('[data-testid="subscription-block"]')?.textContent ?? "";
    expect(sub).toContain("After the audit, $2,500 a month");
    expect(sub).toContain("per-customer contribution margin, customer-supplied cost basis view current on fresh exports");
    expect(sub).toContain("re-measure at 60 to 90 days");
    expect(sub).toContain("what moved on your own numbers");
    expect(sub).toContain("hand-run service, not a software login");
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
  it("renders the chapter rail, marks the first chapter active and keeps the label on the stage", () => {
    const { container } = render(createElement(AuditDemoPlayer));
    const items = container.querySelectorAll('ol[aria-label="Chapters"] button');
    expect(items).toHaveLength(8);
    expect(items[0].getAttribute("aria-current")).toBe("step");
    expect(items[1].getAttribute("aria-current")).toBeNull();
    expect(container.textContent).toContain(DEMO_SYNTHETIC_LABEL);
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
