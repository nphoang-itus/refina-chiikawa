/**
 * Real-event order simulation (F10 “Order simulation”), the browser copy of
 * `backend/app/practice/orders.py`. Both read the same table in
 * `shared/maths_cases.json`; the server result is authoritative.
 * All amounts are whole VND in integers; percentages are rounded half up to
 * one decimal with exact integer arithmetic.
 */

export type Session = {
  date: string;
  reference: number;
  ceiling: number;
  floor: number;
  open: number;
  high: number;
  low: number;
  close: number;
};

export type EventMarket = {
  sessions: Session[];
  /** Sessions before the decision session: its index in `sessions`. */
  before: number;
  lot: number;
  ticks: { from_vnd: number; tick_vnd: number }[];
  settlement: number;
  brokerBp: number;
  sellTaxBp: number;
  index: { date: string; close: number }[] | null;
};

export type BuyOrder = { type: "LO" | "ATO"; price_vnd?: number | null };
export type SellOrder = {
  date: string;
  type: "LO" | "ATC";
  price_vnd?: number | null;
};
export type Order = { shares: number; buy: BuyOrder; sell?: SellOrder | null };

export type OrderError =
  "invalid_lot" | "invalid_price" | "invalid_sell_date" | "insufficient_cash";

export type Historical = {
  buy: { filled: boolean; date: string; price_vnd: number | null } | null;
  sell: {
    filled: boolean;
    date: string | null;
    price_vnd: number | null;
    estimate: { date: string; price_vnd: number } | null;
  } | null;
  buy_fee: number;
  sell_fee: number;
  sell_tax: number;
  cash_end: number;
  profit: number;
  profit_pct: number;
  index_change_pct: number | null;
};

export const fee = (value: number, bp: number): number =>
  Math.floor((value * bp + 5_000) / 10_000);

/** change ÷ base × 100, one decimal, half up (away from zero), as Decimal does. */
function pct(change: number, base: number): number {
  const sign = Math.sign(change) * Math.sign(base);
  const num = Math.abs(change) * 1000;
  const den = Math.abs(base);
  const tenths = Math.floor((2 * num + den) / (2 * den));
  return tenths === 0 ? 0 : (sign * tenths) / 10;
}

/** Index closes may carry decimals: compare them as whole ten-thousandths. */
function indexChange(
  market: EventMarket,
  start: number,
  end: number,
): number | null {
  if (!market.index) return null;
  const scale = (x: number) => Math.round(x * 10_000);
  const first = scale(market.index[start].close);
  const last = scale(market.index[end].close);
  return pct(last - first, first);
}

export function tickAt(market: EventMarket, price: number): number {
  let tick = market.ticks[0].tick_vnd;
  for (const t of market.ticks) if (t.from_vnd <= price) tick = t.tick_vnd;
  return tick;
}

/** Why a limit price is not accepted in a session, or null when it is. */
export function priceProblem(
  market: EventMarket,
  session: Session,
  price: number | null | undefined,
): "band" | "tick" | "missing" | null {
  if (price === null || price === undefined || !Number.isInteger(price))
    return "missing";
  if (price < session.floor || price > session.ceiling) return "band";
  if (price % tickAt(market, price) !== 0) return "tick";
  return null;
}

export const buySessionIndex = (market: EventMarket) => market.before + 1;
export const firstSellIndex = (market: EventMarket) =>
  buySessionIndex(market) + market.settlement;

/** Most cash the buy can take: shares at the limit, or the ceiling for ATO, plus fee. */
export function cashNeeded(market: EventMarket, order: Order): number {
  const session = market.sessions[buySessionIndex(market)];
  const price =
    order.buy.type === "LO" ? (order.buy.price_vnd ?? 0) : session.ceiling;
  const value = order.shares * price;
  return value + fee(value, market.brokerBp);
}

export type Simulation =
  { ok: true; historical: Historical } | { ok: false; error: OrderError };

export function simulate(
  market: EventMarket,
  budget: number,
  order: Order | null,
): Simulation {
  const sessions = market.sessions;
  const decision = market.before;
  const buyIndex = decision + 1;
  const buySession = sessions[buyIndex];
  const last = sessions.length - 1;
  const none = {
    buy: null,
    sell: null,
    buy_fee: 0,
    sell_fee: 0,
    sell_tax: 0,
    cash_end: budget,
    profit: 0,
    profit_pct: 0,
  };
  if (order === null)
    return {
      ok: true,
      historical: {
        ...none,
        index_change_pct: indexChange(market, decision, last),
      },
    };

  const shares = order.shares;
  if (!Number.isInteger(shares) || shares <= 0 || shares % market.lot !== 0)
    return { ok: false, error: "invalid_lot" };
  if (order.buy.type === "LO") {
    if (priceProblem(market, buySession, order.buy.price_vnd))
      return { ok: false, error: "invalid_price" };
  } else if (order.buy.price_vnd != null)
    return { ok: false, error: "invalid_price" };
  const limit = order.buy.type === "LO" ? order.buy.price_vnd! : null;
  if (cashNeeded(market, order) > budget)
    return { ok: false, error: "insufficient_cash" };

  let sellIndex = last;
  let sellLimit: number | null = null;
  if (order.sell) {
    const sellDate = order.sell.date;
    sellIndex = sessions.findIndex(
      (s, i) => i >= buyIndex + market.settlement && s.date === sellDate,
    );
    if (sellIndex < 0) return { ok: false, error: "invalid_sell_date" };
    if (order.sell.type === "LO") {
      if (priceProblem(market, sessions[sellIndex], order.sell.price_vnd))
        return { ok: false, error: "invalid_price" };
      sellLimit = order.sell.price_vnd!;
    } else if (order.sell.price_vnd != null)
      return { ok: false, error: "invalid_price" };
  }

  // A session locked at its ceiling had almost no sellers (F10 “Locked sessions”).
  const lockedBuy = buySession.low === buySession.ceiling;
  if (lockedBuy || (limit !== null && limit < buySession.low))
    return {
      ok: true,
      historical: {
        ...none,
        buy: { filled: false, date: buySession.date, price_vnd: null },
        index_change_pct: indexChange(market, buyIndex, last),
      },
    };
  const bought =
    limit === null ? buySession.open : Math.min(limit, buySession.open);
  const buyValue = shares * bought;
  const buyFee = fee(buyValue, market.brokerBp);

  const sellSession = sessions[sellIndex];
  let fill: { filled: boolean; date: string; price_vnd: number | null } | null =
    null;
  if (order.sell) {
    const price =
      sellSession.high === sellSession.floor // floor-locked: almost no buyers
        ? null
        : sellLimit === null
          ? sellSession.close
          : sellLimit <= sellSession.high
            ? Math.max(sellLimit, sellSession.open)
            : null;
    fill = { filled: price !== null, date: sellSession.date, price_vnd: price };
  }
  let estimate: { date: string; price_vnd: number } | null = null;
  let sold: number;
  if (fill === null || fill.price_vnd === null) {
    sellIndex = last;
    sold = sessions[last].close;
    estimate = { date: sessions[last].date, price_vnd: sold };
  } else sold = fill.price_vnd;

  const sellValue = shares * sold;
  const sellFee = fee(sellValue, market.brokerBp);
  const sellTax = fee(sellValue, market.sellTaxBp);
  const cost = buyValue + buyFee;
  const profit = sellValue - sellFee - sellTax - cost;
  return {
    ok: true,
    historical: {
      buy: { filled: true, date: buySession.date, price_vnd: bought },
      sell: {
        filled: fill !== null && fill.filled,
        date: fill === null ? null : fill.date,
        price_vnd: fill === null ? null : fill.price_vnd,
        estimate,
      },
      buy_fee: buyFee,
      sell_fee: sellFee,
      sell_tax: sellTax,
      cash_end: budget + profit,
      profit,
      profit_pct: pct(profit, cost),
      index_change_pct: indexChange(market, buyIndex, sellIndex),
    },
  };
}

/**
 * The `simple` order level (F10 “Order levels”): the most whole lots the
 * amount covers at D+1's ceiling plus the buy fee, an ATO buy and an ATC sell
 * in the last session; null when the amount is below one lot.
 */
export function simpleShares(
  amount: number,
  lot: number,
  ceiling: number,
  brokerBp: number,
): number {
  // Invert value + roundHalfUp(value × bp / 10 000) ≤ amount, as the server does.
  const lots = Math.floor(
    (amount * 10_000 + 4_999) / (lot * ceiling * (10_000 + brokerBp)),
  );
  return lots * lot;
}

export function simpleOrder(market: EventMarket, amount: number): Order | null {
  const ceiling = market.sessions[buySessionIndex(market)].ceiling;
  const shares = simpleShares(amount, market.lot, ceiling, market.brokerBp);
  if (shares === 0) return null;
  return {
    shares,
    buy: { type: "ATO" },
    sell: { date: market.sessions.at(-1)!.date, type: "ATC" },
  };
}
