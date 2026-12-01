// PK-119: the burned-in video strings obey the same wording rules as the DOM.
import { describe, expect, it } from "vitest";

import { VIDEO_TEXT } from "@/app/demo/video-text";
import { AUDIT_DAYS, AUDIT_PRICE, FOLLOW_ON_PRICE_TEXT } from "@/lib/audit-offer";
import { DEMO_SYNTHETIC_LABEL } from "@/app/demo/chapters";
import { marginViolations } from "./cost-basis-guard";

describe("video text manifest", () => {
  it("has no ADR-006 margin violation and no em dash", () => {
    expect(VIDEO_TEXT.length).toBeGreaterThan(45);
    for (const s of VIDEO_TEXT) {
      expect(s, s).not.toContain("—");
      expect(marginViolations(s), s).toEqual([]);
      expect(s, s).not.toMatch(/autonomous|guarantee|increase (your )?margins?/i);
    }
  });

  it("agrees with the site constants and carries the synthetic label", () => {
    expect(VIDEO_TEXT).toContain(DEMO_SYNTHETIC_LABEL);
    const all = VIDEO_TEXT.join(" ");
    expect(all).toContain(`${AUDIT_DAYS}-day`);
    expect(all).toContain(`${AUDIT_PRICE} fixed`);
    expect(all).toContain(`${FOLLOW_ON_PRICE_TEXT} a month`);
    expect(all).toContain("No audit-fee credit on the first two audits");
    expect(all).not.toContain("software login");
    for (const s of ["Coming next : In development", "In development. Not yet available.", "Shown on synthetic data", "Today"]) {
      expect(VIDEO_TEXT).toContain(s);
    }
  });
});
