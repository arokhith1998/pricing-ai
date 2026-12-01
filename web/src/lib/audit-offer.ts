// Single source for the audit's commercial terms, so the landing page and the
// /audit page cannot drift apart. Source: the founder's
// one-page offer (gtm/ai-margin-audit-offer.md) and F4 in the 2026-11-10
// founder decisions. The fee is fixed and paid upfront. The 14-day clock
// starts the day the files arrive and check out, not at signature.
export const AUDIT_PRICE = "$7,500";
export const AUDIT_DAYS = 14;
// F16: a delivery guarantee only, never an outcome guarantee.
// F20 (2026-12-01): the follow-on subscription price is public.
export const AUDIT_DELIVERY_GUARANTEE = "If we do not deliver the 14-day readout, you pay nothing.";
export const FOLLOW_ON_PRICE = 2500;
export const FOLLOW_ON_PRICE_TEXT = `$${FOLLOW_ON_PRICE.toLocaleString("en-US")}`;
export const AUDIT_FOLLOW_ON = `After the audit, ${FOLLOW_ON_PRICE_TEXT} a month keeps your per-customer view current on fresh exports and re-measures at 60 to 90 days. Hand-run on your exports today; API connection and dashboard in development. No audit-fee credit on the first two audits.`;
export const AUDIT_PRICE_LINE = `${AUDIT_PRICE} fixed, paid upfront`;
// The only label a margin figure may carry on this site (ADR-006, ADR-007).
export const COST_BASIS_LABEL = "contribution margin, customer-supplied cost basis";
