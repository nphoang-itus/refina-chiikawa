import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import {
  simpleShares,
  simulate,
  type EventMarket,
  type Order,
} from "@/lib/eventMaths";

/** The F10 order table shared with the backend (`shared/maths_cases.json`). */
const table = JSON.parse(
  readFileSync(
    new URL("../../shared/maths_cases.json", import.meta.url),
    "utf8",
  ),
) as {
  order_event: {
    sessions: EventMarket["sessions"];
    window: { before: number; after: number };
    rules: {
      lot: number;
      ticks: EventMarket["ticks"];
      settlement_sessions: number;
    };
    fees: { broker_bp: number; sell_tax_bp: number };
    index: { closes: { date: string; close: number }[] } | null;
  };
  order_cases: {
    name: string;
    budget: number;
    order: Order | null;
    expected: Record<string, unknown>;
    sessions?: EventMarket["sessions"];
    tick_vnd?: number;
  }[];
  simple_order_cases: {
    amount: number;
    lot: number;
    ceiling: number;
    broker_bp: number;
    last_date: string;
    shares: number;
  }[];
};

const base = table.order_event;

test.each(table.order_cases.map((c) => [c.name, c] as const))(
  "event order: %s",
  (_name, row) => {
    const market: EventMarket = {
      sessions: row.sessions ?? base.sessions,
      before: base.window.before,
      lot: base.rules.lot,
      ticks: row.tick_vnd
        ? [{ from_vnd: 0, tick_vnd: row.tick_vnd }]
        : base.rules.ticks,
      settlement: base.rules.settlement_sessions,
      brokerBp: base.fees.broker_bp,
      sellTaxBp: base.fees.sell_tax_bp,
      index: base.index?.closes ?? null,
    };
    const result = simulate(market, row.budget, row.order);
    expect(result.ok).toBe(true);
    if (result.ok) expect(result.historical).toEqual(row.expected);
  },
);

test("order validation errors", () => {
  const market: EventMarket = {
    sessions: base.sessions,
    before: base.window.before,
    lot: base.rules.lot,
    ticks: base.rules.ticks,
    settlement: base.rules.settlement_sessions,
    brokerBp: base.fees.broker_bp,
    sellTaxBp: base.fees.sell_tax_bp,
    index: null,
  };
  const ato = { type: "ATO" as const };
  const run = (order: Order, budget = 50_000_000) => {
    const r = simulate(market, budget, order);
    return r.ok ? "ok" : r.error;
  };
  expect(run({ shares: 150, buy: ato })).toBe("invalid_lot");
  expect(run({ shares: 100, buy: { type: "LO", price_vnd: 30000 } })).toBe(
    "invalid_price",
  );
  expect(run({ shares: 100, buy: { type: "LO", price_vnd: 20050 } })).toBe(
    "invalid_price",
  );
  expect(
    run({ shares: 100, buy: ato, sell: { date: "2024-01-05", type: "ATC" } }),
  ).toBe("invalid_sell_date");
  expect(run({ shares: 3000, buy: ato })).toBe("insufficient_cash");
});

test.each(table.simple_order_cases.map((c) => [c.amount, c] as const))(
  "simple order for %s VND matches the shared table",
  (_, c) => {
    expect(simpleShares(c.amount, c.lot, c.ceiling, c.broker_bp)).toBe(
      c.shares,
    );
  },
);
