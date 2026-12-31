"use strict";
const LIMIT = 2_000_000;
function readCSV(source, delimiter) {
  const rows = [];
  let row = [],
    field = "",
    quote = false,
    after = false,
    count = 0;
  function push() {
    if (++count > 250000 || row.length >= 500) throw Error("size");
    row.push(field);
    field = "";
    after = false;
  }
  source = source.replace(/^\uFEFF/, "");
  for (let i = 0; i < source.length; i++) {
    const c = source[i];
    if (quote) {
      if (c !== '"') field += c;
      else if (source[i + 1] === '"') {
        field += '"';
        i++;
      } else {
        quote = false;
        after = true;
      }
    } else if (c === delimiter) push();
    else if (c === "\r" || c === "\n") {
      if (field || row.length || after) {
        push();
        rows.push(row);
        row = [];
      }
      if (c === "\r" && source[i + 1] === "\n") i++;
    } else if (after) throw Error("csv");
    else if (c === '"' && !field) quote = true;
    else if (c === '"') throw Error("csv");
    else field += c;
  }
  if (quote) throw Error("csv");
  if (field || row.length || after) {
    push();
    rows.push(row);
  }
  if (rows.length < 2 || rows.some((r) => r.length !== rows[0].length))
    throw Error("csv");
  return rows;
}
function cleanCSV(source, delimiter, trim, dedupe) {
  const [head, ...rows] = readCSV(source, delimiter);
  const seen = new Set(),
    data = [];
  for (const row of rows) {
    const r = trim ? row.map((s) => s.trim()) : row;
    const key = JSON.stringify(r);
    if (!dedupe || !seen.has(key)) data.push(r);
    seen.add(key);
  }
  return {
    head: trim ? head.map((s) => s.trim()) : head,
    data,
    removed: rows.length - data.length,
  };
}
function fromJSON(source) {
  let items;
  try {
    items = JSON.parse(source);
  } catch {
    throw Error("json");
  }
  if (
    !Array.isArray(items) ||
    !items.length ||
    items.some((r) => !r || typeof r !== "object" || Array.isArray(r))
  )
    throw Error("json");
  const head = [...new Set(items.flatMap(Object.keys))];
  if (!head.length) throw Error("json");
  if (head.length > 500 || head.length * items.length > 250000)
    throw Error("size");
  const data = items.map((r) =>
    head.map((k) => {
      if (!Object.hasOwn(r, k)) return "";
      const v = r[k];
      if (
        typeof v === "number" &&
        Number.isInteger(v) &&
        !Number.isSafeInteger(v)
      )
        throw Error("precision");
      return typeof v === "string" ? v : JSON.stringify(v);
    }),
  );
  return { head, data };
}
function lines(s) {
  return s.split(/\r\n?|\n/).filter((x) => x.trim().length);
}
function compare(left, right, trim, fold, labels) {
  const map = new Map();
  for (const [index, text] of [left, right].entries()) {
    const input = lines(text);
    if (!input.length) throw Error("empty");
    if (input.length > 100000) throw Error("size");
    for (let value of input) {
      if (trim) value = value.trim();
      const key = fold ? value.toLowerCase() : value;
      if (!map.has(key)) map.set(key, [value, 0, 0]);
      map.get(key)[1 + index]++;
    }
  }
  const data = Array.from(map.values(), ([key, a, b]) => [
    key,
    a,
    b,
    labels[!a ? 2 : !b ? 1 : a !== b ? 3 : 0],
  ]);
  return {
    head: ["ID", "A", "B", labels[4]],
    data,
    labels: labels.slice(0, 4),
  };
}
function exportCSV(rows) {
  const encode = (v) => {
    let s = String(v);
    if (/^\s*[=+@-]/.test(s) && !/^-[0-9]+(?:\.[0-9]+)?$/.test(s)) s = "'" + s;
    return '"' + s.replaceAll('"', '""') + '"';
  };
  return rows.map((row) => row.map(encode).join(",")).join("\r\n");
}
