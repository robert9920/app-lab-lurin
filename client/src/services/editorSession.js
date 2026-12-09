let owner;
const editors = new Map();
export function setEditorOwner(id) {
  if (owner !== id) {
    for (const e of editors.values()) e.closed = true;
    editors.clear();
    owner = id;
  }
}
export function getEditor(user, route) {
  setEditorOwner(user);
  if (!editors.has(route))
    editors.set(route, {
      route,
      key: crypto.randomUUID(),
      writing: Promise.resolve(),
    });
  return editors.get(route);
}
export function forgetEditor(editor) {
  if (editors.get(editor.route) === editor) editors.delete(editor.route);
}

export function forgetDraft(rid) {
  for (const editor of editors.values()) {
    if (editor.route === rid || editor.rid === rid) {
      editor.closed = true;
      forgetEditor(editor);
    }
  }
}
