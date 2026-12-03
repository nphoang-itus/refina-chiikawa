/** Whole-number input with a label, an optional hint and an error line. */
export function AmountInput({
  id,
  label,
  value,
  onChange,
  invalid,
  hint,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (v: string) => void;
  invalid: string | null;
  hint?: string;
}) {
  const described = [hint && `${id}-hint`, invalid && `${id}-error`]
    .filter(Boolean)
    .join(" ");
  return (
    <div className="mt-3">
      <label htmlFor={id} className="block font-medium">
        {label}
      </label>
      <input
        id={id}
        inputMode="numeric"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={invalid !== null}
        aria-describedby={described || undefined}
        className="mt-1.5 min-h-12 w-full rounded-control border border-border-strong bg-surface px-4 text-base tabular-nums aria-invalid:border-danger"
      />
      {hint && (
        <p id={`${id}-hint`} className="mt-1.5 text-sm text-muted-foreground">
          {hint}
        </p>
      )}
      {invalid && (
        <p id={`${id}-error`} className="mt-1.5 text-sm text-danger">
          {invalid}
        </p>
      )}
    </div>
  );
}
