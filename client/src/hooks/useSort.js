import { useCallback, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { nextSort } from "../services/sorting";

// Sort kept in the URL (sort/dir) so it survives reloads and the return link;
// changing it restarts pagination like any other query change.
export function useUrlSort() {
  const [params, setParams] = useSearchParams();
  const sort = {
    key: params.get("sort") || "",
    dir: params.get("dir") === "desc" ? "desc" : "asc",
  };
  const toggle = (key) => {
    const next = nextSort(sort, key);
    const p = new URLSearchParams(params);
    if (next.key) {
      p.set("sort", next.key);
      p.set("dir", next.dir);
    } else {
      p.delete("sort");
      p.delete("dir");
    }
    p.delete("page");
    setParams(p, { replace: true });
  };
  return [sort, toggle];
}

// Sort for tables whose rows are already loaded in the page.
export function useLocalSort() {
  const [sort, setSort] = useState({ key: "", dir: "asc" });
  const toggle = useCallback((key) => setSort((old) => nextSort(old, key)), []);
  return [sort, toggle];
}
