import { useState, useEffect, useRef } from "react";
export default function RequestSearch({
  value,
  onChange,
  placeholder = "Código o proyecto",
}) {
  const [text, setText] = useState(value);
  const timer = useRef(null);
  useEffect(() => {
    setText(value);
    return () => clearTimeout(timer.current);
  }, [value]);
  return (
    <input
      placeholder={placeholder}
      value={text}
      onChange={(e) => {
        const next = e.target.value;
        setText(next);
        clearTimeout(timer.current);
        timer.current = setTimeout(() => onChange(next), 250);
      }}
    />
  );
}
