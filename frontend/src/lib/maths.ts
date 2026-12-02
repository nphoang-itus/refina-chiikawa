/** F2 maths: BigInt VND, returns in basis points, round half up per value. */

const BP = 10_000n;

export interface Outcome {
  allocatedVnd: number;
  totalVnd: number;
}

export interface Consequences {
  allocationPct: number;
  favourable: Outcome;
  adverse: Outcome;
}

/** Round a non-negative fraction num/den half up to an integer. */
function roundHalfUp(num: bigint, den: bigint): bigint {
  if (num < 0n) throw new RangeError("negative amount");
  return (num * 2n + den) / (den * 2n);
}

function outcome(budget: bigint, allocation: bigint, bp: bigint): Outcome {
  return {
    allocatedVnd: Number(roundHalfUp(allocation * (BP + bp), BP)),
    totalVnd: Number(roundHalfUp(budget * BP + allocation * bp, BP)),
  };
}

/** allocation ÷ budget × 100, half up to one decimal. */
export function allocationPct(budget: number, allocation: number): number {
  return Number(roundHalfUp(BigInt(allocation) * 1000n, BigInt(budget))) / 10;
}

/** A preset share of the budget, rounded down to whole VND. */
export function presetAllocation(budget: number, percent: number): number {
  return Number((BigInt(budget) * BigInt(percent)) / 100n);
}

export function consequences(
  budget: number,
  allocation: number,
  favourableBp: number,
  adverseBp: number,
): Consequences {
  if (!Number.isSafeInteger(budget) || !Number.isSafeInteger(allocation)) {
    throw new RangeError("amounts must be whole VND");
  }
  if (budget <= 0 || allocation < 0 || allocation > budget) {
    throw new RangeError("allocation must be between 0 and the budget");
  }
  const b = BigInt(budget);
  const a = BigInt(allocation);
  return {
    allocationPct: allocationPct(budget, allocation),
    favourable: outcome(b, a, BigInt(favourableBp)),
    adverse: outcome(b, a, BigInt(adverseBp)),
  };
}
