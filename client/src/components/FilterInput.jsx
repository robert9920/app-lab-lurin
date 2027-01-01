import { useEffect, useRef, useState } from "react";
import { Field } from "./ui";

// Waits until the user stops typing and applies the value to the latest filters.
export default function FilterInput({ value, onChange, ...props }) {
  const [text, setText] = useState(value);
  const timer = useRef(null),
    apply = useRef(onChange);
  useEffect(() => {
    apply.current = onChange;
  });
  useEffect(() => {
    setText(value);
    return () => clearTimeout(timer.current);
  }, [value]);
  return (
    <input
      {...props}
      value={text}
      onChange={(e) => {
        const next = e.target.value;
        setText(next);
        clearTimeout(timer.current);
        // The browser reports years such as 0002 while 2026 is being typed.
        if (props.type === "date" && next && next < "2000") return;
        timer.current = setTimeout(() => apply.current(next), 250);
      }}
    />
  );
}

export function DateFilters({ params, filter, label }) {
  const from = params.get("created_from") || "",
    to = params.get("created_to") || "";
  return (
    <div className="filter-dates">
      <Field label={label + " desde"}>
        <FilterInput
          type="date"
          value={from}
          max={to || undefined}
          onChange={(v) => filter("created_from", v)}
        />
      </Field>
      <Field label={label + " hasta"}>
        <FilterInput
          type="date"
          value={to}
          min={from || undefined}
          onChange={(v) => filter("created_to", v)}
        />
      </Field>
    </div>
  );
}
