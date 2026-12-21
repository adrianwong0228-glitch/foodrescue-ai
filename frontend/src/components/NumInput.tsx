import { useEffect, useState } from "react";

/**
 * Numeric input that behaves like users expect:
 * - can be fully cleared while typing (no forced "0")
 * - no leading zeros ("020.00" can never appear)
 * - decimals preserved while typing ("12.5" stays "12.5")
 * - on blur the value normalises ("12." -> "12", "" -> placeholder min)
 * - commits a valid number to the parent on every change
 */
export function NumInput({
  value, onCommit, min = 0, max, step, className = "", ariaLabel, disabled,
}: {
  value: number;
  onCommit: (n: number) => void;
  min?: number;
  max?: number;
  step?: number;
  className?: string;
  ariaLabel?: string;
  disabled?: boolean;
}) {
  const [text, setText] = useState(String(value));

  // sync when the parent value changes externally (e.g. form reset)
  useEffect(() => {
    setText(value === 0 && text.trim() === "" ? "" : String(value));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);

  function sanitize(raw: string): string {
    // strip leading zeros: "02" -> "2", keep "0.5" and "0"
    let t = raw.replace(/[^\d.]/g, "");
    t = t.replace(/(\..*)\./g, "$1");            // single dot
    t = t.replace(/^0+(\d)/, "$1");              // leading zeros before digits
    t = t.replace(/^0+(?=\.)/, "0");             // keep single leading "0" before dot
    return t;
  }

  function commit(t: string) {
    if (t === "" || t === ".") return;           // allow empty while typing
    let n = parseFloat(t);
    if (Number.isNaN(n)) return;
    if (min !== undefined && n < min) n = min;
    if (max !== undefined && n > max) n = max;
    onCommit(n);
  }

  return (
    <input
      type="text"
      inputMode="decimal"
      className={className}
      aria-label={ariaLabel}
      disabled={disabled}
      value={text}
      placeholder={String(min)}
      onChange={(e) => {
        const t = sanitize(e.target.value);
        setText(t);
        commit(t);
      }}
      onBlur={() => {
        if (text === "" || text === ".") {
          setText(String(min));
          onCommit(min);
        } else {
          const n = parseFloat(text);
          if (!Number.isNaN(n)) setText(String(n));   // "12." -> "12"
          commit(text);
        }
      }}
      {...(step !== undefined ? { "data-step": step } : {})}
    />
  );
}
