import { expect, test } from "vitest";
import { charCount, normalizeText, textProblem } from "@/lib/text";

test("F3 input rules", () => {
  expect(textProblem("a".repeat(19))).toBe("too_short");
  expect(textProblem("a".repeat(20))).toBeNull();
  expect(textProblem("a".repeat(3001))).toBe("too_long");
  expect(textProblem("  https://example.vn/a  www.example.vn ")).toBe(
    "url_only",
  );
  expect(
    textProblem("Xem tin này https://example.vn/a ngay hôm nay nhé"),
  ).toBeNull();
});

test("counts code points after NFC and normalises whitespace", () => {
  expect(charCount("Việt".normalize("NFD"))).toBe(4);
  expect(normalizeText(" a\r\n\tb  ")).toBe("a b");
});
