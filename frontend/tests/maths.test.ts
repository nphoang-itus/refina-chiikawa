import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { consequences, presetAllocation, simpleOrder } from "@/lib/maths";
import {
  formatPct,
  formatRate,
  formatVietnamTime,
  formatVnd,
  parseVnd,
} from "@/lib/format";

interface Case {
  budget: number;
  allocation: number;
  allocation_preset_pct?: number;
  favourable_bp: number;
  adverse_bp: number;
  allocation_pct: number;
  favourable_allocated: number;
  favourable_total: number;
  adverse_allocated: number;
  adverse_total: number;
}

const table = JSON.parse(
  readFileSync(
    new URL("../../shared/maths_cases.json", import.meta.url),
    "utf8",
  ),
) as {
  cases: Case[];
  simple_order_cases: {
    amount: number;
    lot: number;
    ceiling: number;
    broker_bp: number;
    last_date: string;
    shares: number;
  }[];
};

test.each(table.cases)("shared maths row $budget / $allocation", (row) => {
  const allocation =
    row.allocation_preset_pct === undefined
      ? row.allocation
      : presetAllocation(row.budget, row.allocation_preset_pct);
  expect(allocation).toBe(row.allocation);
  const result = consequences(
    row.budget,
    allocation,
    row.favourable_bp,
    row.adverse_bp,
  );
  expect(result).toEqual({
    allocationPct: row.allocation_pct,
    favourable: {
      allocatedVnd: row.favourable_allocated,
      totalVnd: row.favourable_total,
    },
    adverse: {
      allocatedVnd: row.adverse_allocated,
      totalVnd: row.adverse_total,
    },
  });
});

test("rejects amounts outside the budget", () => {
  expect(() => consequences(100, 101, 1000, -2000)).toThrow(RangeError);
  expect(() => consequences(100, 1.5, 1000, -2000)).toThrow(RangeError);
});

test("formats VND, rates, percentages and Vietnam time", () => {
  expect(formatVnd(2050000)).toBe("2.050.000 đ");
  expect(formatRate(1000)).toBe("+10%");
  expect(formatRate(-2000)).toBe("-20%");
  expect(formatRate(-1250)).toBe("-12,5%");
  expect(formatPct(16.7)).toBe("16,7");
  expect(formatVietnamTime("2026-07-02T17:05:00Z")).toBe("00:05 03/07/2026");
  expect(parseVnd("2.000.000")).toBe(2000000);
  expect(parseVnd("2,5")).toBeNull();
});

test.each(table.simple_order_cases)(
  "simple order within $amount VND",
  (row) => {
    const order = simpleOrder(
      row.amount,
      row.lot,
      row.ceiling,
      row.broker_bp,
      row.last_date,
    );
    expect(order).toEqual(
      row.shares === 0
        ? null
        : {
            shares: row.shares,
            buy: { type: "ATO" },
            sell: { type: "ATC", date: row.last_date },
          },
    );
  },
);
