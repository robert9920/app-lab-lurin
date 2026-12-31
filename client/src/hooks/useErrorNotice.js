import { useCallback, useEffect, useRef, useState } from "react";

// Each occurrence has an identity, even when its message repeats. It lasts 10 s
// plus the 500 ms fade of .transient-error, unless the user closes it.
export default function useErrorNotice() {
  const [notice, setNotice] = useState(null);
  const occurrence = useRef(0);
  const report = useCallback((message) => {
    setNotice(
      message
        ? {
            message: String(message),
            id: ++occurrence.current,
            dismiss: () => setNotice(null),
          }
        : null,
    );
  }, []);
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(null), 10500);
    return () => clearTimeout(timer);
  }, [notice]);
  return [notice, report];
}
