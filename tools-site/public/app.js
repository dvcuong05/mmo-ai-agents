"use strict";
const $ = (s) => document.querySelector(s);
let vi = navigator.language.startsWith("vi");
try {
  vi = (localStorage.lang || (vi ? "vi" : "en")) === "vi";
} catch {}
const t = (en, vn) => (vi ? vn : en);
const paths = {
  compare: "M4 7h16l-4-4m4 14H4l4 4",
  clean: "M4 12h16v8H4zM8 12V9a4 4 0 0 1 8 0v3M9 17v3m6-3v3M18 2v5m-2-2h5",
  json: "M9 3H7q-2 0-2 3v3l-2 3 2 3v3q0 3 2 3h2M15 3h2q2 0 2 3v3l2 3-2 3v3q0 3-2 3h-2",
  profit: "M3 3v18h18M7 15l5-6 3 3 6-8m-6 0h6v6",
  break: "M3 20h18M4 16 20 4M4 10h16M12 7v6",
  privacy: "M12 2 3 6v5c0 5 5 10 9 11 4-1 9-6 9-11V6ZM8 12l3 3 5-6",
  lang: "M2 12a10 10 0 1 1 20 0 10 10 0 1 1-20 0M2 12h20M12 2q-9 10 0 20 9-10 0-20",
  load: "M4 5h16v14H4zM4 10h16M10 10v9",
  upload: "M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5",
  down: "M12 3v13m-5-5 5 5 5-5M4 16v5h16v-5",
  tip: "M2 12a10 10 0 1 1 20 0 10 10 0 1 1-20 0M12 11v6m0-10v.1",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  reset: "M3 11a9 9 0 1 1 2 7M3 5v6h6",
};
const icon = (k) =>
  `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[k]}"/></svg>`;
const names = {
  compare: [
    "Compare lists",
    "Đối chiếu danh sách",
    "Find matches, missing items and duplicate counts across two lists.",
    "Tìm các mục trùng, mục bị thiếu và chênh lệch số lần xuất hiện giữa hai danh sách.",
  ],
  clean: [
    "Clean CSV",
    "Làm sạch CSV",
    "Trim extra spaces and remove duplicate rows without changing the order.",
    "Xóa khoảng trắng và loại bỏ dòng trùng, giữ nguyên thứ tự.",
  ],
  json: [
    "JSON to CSV",
    "JSON sang CSV",
    "Turn an array of JSON objects into a spreadsheet-ready table.",
    "Chuyển mảng đối tượng JSON thành bảng dữ liệu.",
  ],
  profit: [
    "Profit margin",
    "Lãi mỗi đơn",
    "See how much each sale earns after costs and fees.",
    "Tính số tiền còn lại sau khi trừ chi phí và phí bán hàng.",
  ],
  break: [
    "Break-even point",
    "Điểm hòa vốn",
    "Estimate the sales volume needed to cover fixed costs.",
    "Ước tính số đơn tối thiểu để bù chi phí cố định.",
  ],
};
const examples = {
  compare: [
    "SKU-1001\nSKU-1002\nSKU-1003\nSKU-1003\nSKU-1004",
    "SKU-1002\nSKU-1003\nSKU-1004\nSKU-1005",
  ],
  clean: [
    'ID, Product, City\n101,  Tea ,Hanoi\n102,Coffee,London \n101,Tea,Hanoi\n103,"Mint, fresh",Tokyo',
  ],
  json: [
    '[\n  {"id": 101, "product": "Tea", "stock": 16},\n  {"id": 102, "product": "Coffee", "stock": 24}\n]',
  ],
};
let key,
  version = 0;
const drafts = {};
const title = (k) => names[k][vi ? 1 : 0];
function show() {
  key = Object.hasOwn(names, location.hash.slice(1))
    ? location.hash.slice(1)
    : "compare";
  version++;
  document.documentElement.lang = vi ? "vi" : "en";
  document.title = title(key) + " · Kỹ Năng Số Tools";
  $("#controls").innerHTML =
    `<button class="link" id="privacy" aria-label="${t("Privacy", "Riêng tư")}">${icon("privacy")}<span>${t("Privacy", "Riêng tư")}</span></button><button id="lang">${icon("lang")}${vi ? "English" : "Tiếng Việt"}</button>`;
  $("#lang").onclick = () => {
    vi = !vi;
    try {
      localStorage.lang = vi ? "vi" : "en";
    } catch {}
    show();
  };
  $("#privacy").onclick = () => {
    $("article").innerHTML =
      `<h2>${t("Your files stay on this device", "Tệp được xử lý trên thiết bị")}</h2><p>${t("These tools run in your browser. We do not upload your files or store the text you enter. Switching tools keeps your drafts in this tab until you reload it. Only your language preference is saved.", "Các công cụ không tải tệp lên máy chủ. Dữ liệu tạm còn trong thẻ khi chuyển công cụ và bị xóa khi tải lại. Chỉ lựa chọn ngôn ngữ được lưu.")}</p><p>${t("The hosting provider may process connection metadata. Downloaded files and the clipboard remain under your control.", "Nhà cung cấp mạng có thể xử lý thông tin kết nối. Bạn quản lý tệp đã tải xuống và dữ liệu trong bộ nhớ đệm sao chép.")}</p><button class="primary">${t("Close", "Đóng")}</button>`;
    $("article button").onclick = () => $("dialog").close();
    $("dialog").showModal();
  };
  $("nav").innerHTML = Object.keys(names)
    .map(
      (k, i) =>
        (i === 0 || i === 3
          ? `<div class="group">${i === 0 ? t("Data tools", "Dữ liệu") : t("Business", "Kinh doanh")}</div>`
          : "") +
        `<a href="#${k}" ${key === k ? 'class="current" aria-current="page"' : ""}>${icon(k)}${title(k)}</a>`,
    )
    .join("");
  $("main").innerHTML =
    `<section class="hero"><div><h1>${title(key)}</h1><p>${names[key][vi ? 3 : 2]}</p></div><img src="/art.svg" alt=""></section><section class="card" id="work"></section><section hidden class="card" id="result" aria-live="polite"></section><div class="tip">${icon("tip")}<span id="tip"></span></div>`;
  if (examples[key]) dataTools();
  else calculator();
  const active = $("nav .current");
  $("nav").scrollLeft = Math.max(0, active.offsetLeft - 35);
}
const errors = () => ({
  size: t(
    "Input too large. Use smaller files or fewer rows.",
    "Dữ liệu quá lớn. Chọn tệp nhỏ hơn hoặc giảm số dòng.",
  ),
  empty: t(
    "Please enter items in both lists.",
    "Hãy nhập dữ liệu cho cả hai danh sách.",
  ),
  csv: t(
    "Check your separator, header and column count. Use at least one data row.",
    "Kiểm tra dấu phân cách, tiêu đề và số cột. Cần ít nhất một dòng dữ liệu.",
  ),
  json: t(
    "Use a non-empty JSON array of objects.",
    "Hãy nhập một mảng JSON có ít nhất một đối tượng.",
  ),
  precision: t(
    "Wrap large integer IDs in quotes before converting.",
    "Đặt mã số dài trong dấu ngoặc kép trước khi chuyển đổi.",
  ),
  file: t(
    "Choose a UTF-8 text file in the indicated format.",
    "Chọn tệp văn bản UTF-8 đúng định dạng.",
  ),
});
function dataTools() {
  const pair = key === "compare",
    csv = key === "clean";
  const action = pair
    ? title(key)
    : csv
      ? t("Clean data", "Làm sạch")
      : t("Convert to CSV", "Chuyển sang CSV");
  const accept = pair
    ? ".txt,.csv,.tsv"
    : csv
      ? ".csv,.tsv,.txt"
      : ".json,.txt";
  const checkbox = (id, label) =>
    `<label><input type="checkbox" id="${id}" checked>${label}</label>`;
  const field = (
    letter,
    i,
  ) => `<div class="field"><div class="row apart"><label for="box${i}">${pair ? `<b>${letter}</b>${t("List", "Danh sách")} ${letter}` : csv ? "CSV / TSV" : "JSON"}</label><button id="pick${i}">${icon("upload")}${t("Import", "Chọn tệp")}</button><input type="file" hidden id="file${i}" accept="${accept}"></div>
    <textarea autocomplete="off" autocapitalize="off" spellcheck="false" id="box${i}" rows="${pair ? 6 : 9}" placeholder="${pair ? t("Paste or drop a file, one item per line…", "Dán mỗi mục một dòng hoặc thả tệp…") : t("Paste data or drop a file here…", "Dán dữ liệu hoặc thả tệp vào đây…")}"></textarea>
    <div class="row apart foot"><span id="count${i}"></span><button class="link" id="clear${i}">${t("Clear", "Xóa")}</button></div></div>`;
  $("#work").innerHTML =
    `<div class="row apart actions"><h2>${pair ? t("Your lists", "Danh sách của bạn") : t("Input data", "Dữ liệu đầu vào")}</h2><button class="link" id="sample">${icon("load")}${t("Try sample data", "Dùng dữ liệu mẫu")}</button></div>
    <div class="grid ${pair ? "" : "one"}">${field("A", 0)}${pair ? field("B", 1) : ""}</div>
    <div class="row options">${
      pair
        ? checkbox("trim", t("Trim spaces", "Cắt khoảng trắng")) +
          checkbox("fold", t("Ignore case", "Bỏ qua hoa thường"))
        : csv
          ? checkbox("trim", t("Trim spaces", "Cắt khoảng trắng")) +
            checkbox("dedupe", t("Remove duplicates", "Loại dòng trùng")) +
            `<select aria-label="${t("Separator", "Phân cách")}" id="sep"><option value=",">${t("Comma", "Dấu phẩy")}</option><option value=";">${t("Semicolon", "Chấm phẩy")}</option><option value="tab">Tab</option></select>`
          : "<small>" +
            t(
              "Nested objects and arrays remain JSON inside a cell.",
              "Đối tượng và mảng lồng nhau được giữ dưới dạng JSON trong ô.",
            ) +
            "</small>"
    }</div>
    <div id="error" role="alert"></div><div class="row apart bottom"><span class="row privacy">${icon("privacy")}${t("Processed on your device", "Xử lý ngay trên thiết bị")}</span>
    <button id="run" class="primary">${action} ${icon("arrow")}</button></div>`;
  $("#tip").textContent =
    (pair
      ? t(
          "For Excel, copy one column per list without headers. Repeated values are counted.",
          "Với Excel, sao chép mỗi cột vào một danh sách, bỏ tiêu đề. Mục lặp được đếm riêng.",
        )
      : csv
        ? t(
            "Include headers. Duplicate checks compare the entire row.",
            "Giữ dòng tiêu đề. Công cụ so sánh toàn bộ dòng để tìm trùng.",
          )
        : t(
            "Use quotes for IDs and precise decimals.",
            "Đặt mã và số thập phân cần độ chính xác cao trong dấu ngoặc kép.",
          )) + t(" UTF-8 · 2 MB per input.", " UTF-8 · 2 MB mỗi ô.");
  const current = key,
    generation = version;
  const inputs = [...document.querySelectorAll("textarea")];
  const update = () => {
    drafts[key] = inputs.map((el) => el.value);
    inputs.forEach(
      (el, i) =>
        ($("#count" + i).textContent =
          lines(el.value).length + " " + t("lines", "dòng")),
    );
    $("#result").hidden = true;
    $("#error").textContent = "";
  };
  inputs.forEach((el, i) => {
    el.value = drafts[key]?.[i] || "";
    el.oninput = update;
    const area = el.closest(".field"),
      file = $("#file" + i);
    const importFile = async (f) => {
      if (!f) return;
      try {
        if (f.size > LIMIT) throw Error("size");
        if (
          !accept.split(",").some((ext) => f.name.toLowerCase().endsWith(ext))
        )
          throw Error("file");
        const text = new TextDecoder("utf-8", { fatal: true }).decode(
          await f.arrayBuffer(),
        );
        if (current !== key || generation !== version) return;
        if (text.includes("\0")) throw Error("file");
        el.value = text;
        if (csv && f.name.toLowerCase().endsWith(".tsv"))
          $("#sep").value = "tab";
        update();
      } catch (e) {
        if (generation === version)
          $("#error").textContent = errors()[e.message] || errors().file;
      }
    };
    $("#pick" + i).onclick = () => file.click();
    file.onchange = () => {
      importFile(file.files[0]);
      file.value = "";
    };
    area.ondragover = (e) => {
      e.preventDefault();
      area.classList.add("drag");
    };
    area.ondragleave = () => area.classList.remove("drag");
    area.ondrop = (e) => {
      e.preventDefault();
      area.classList.remove("drag");
      importFile(e.dataTransfer.files[0]);
    };
    $("#clear" + i).onclick = () => {
      el.value = "";
      update();
      el.focus();
    };
  });
  update();
  $(".options").onchange = update;
  $("#sample").onclick = () => {
    inputs.forEach((el, i) => (el.value = examples[key][i]));
    if (csv) $("#sep").value = ",";
    update();
  };
  $("#run").onclick = () => {
    try {
      update();
      if (inputs.some((el) => new Blob([el.value]).size > LIMIT))
        throw Error("size");
      const [a, b] = drafts[key];
      const result = pair
        ? compare(
            a,
            b,
            $("#trim").checked,
            $("#fold").checked,
            vi
              ? ["Khớp", "Chỉ A", "Chỉ B", "Khác số lần", "Trạng thái"]
              : ["Matched", "Only A", "Only B", "Unequal counts", "Status"],
          )
        : csv
          ? cleanCSV(
              a,
              $("#sep").value === "tab" ? "\t" : $("#sep").value,
              $("#trim").checked,
              $("#dedupe").checked,
            )
          : fromJSON(a);
      results(result);
    } catch (e) {
      $("#error").textContent = errors()[e.message] || errors().size;
    }
  };
}
function results({ head, data, labels, removed }) {
  const box = $("#result");
  box.hidden = false;
  box.innerHTML = `<div class="row apart"><h2>${t("Results", "Kết quả")} · ${data.length}</h2>
    <div class="row"><button id="copy">${t("Copy CSV", "Sao chép CSV")}</button><button id="save" class="primary">${icon("down")}${t("Download CSV", "Tải CSV")}</button></div></div>
    <div class="filters row"></div><div class="out"><table><thead></thead><tbody></tbody></table></div><p class="muted" id="preview"></p>`;
  const row = (values, tag) => {
    const tr = document.createElement("tr");
    for (const v of values) {
      const td = document.createElement(tag);
      td.textContent = v;
      tr.append(td);
    }
    return tr;
  };
  $("thead").append(row(head, "th"));
  const filters = labels ? [t("All", "Tất cả"), ...labels] : [];
  let selected = data;
  function draw(idx = 0) {
    selected = idx ? data.filter((r) => r[3] === filters[idx]) : data;
    $("tbody").replaceChildren(
      ...selected.slice(0, 40).map((r) => row(r, "td")),
    );
    $("#preview").textContent =
      t("Showing ", "Hiển thị ") +
      Math.min(40, selected.length) +
      " / " +
      selected.length +
      t(
        " rows. Export includes all filtered rows.",
        " dòng. Tệp xuất gồm tất cả các dòng đã lọc.",
      );
    $(".filters")
      .querySelectorAll("button")
      .forEach((btn, i) => btn.classList.toggle("selected", idx === i));
    $("#copy").textContent = t("Copy CSV", "Sao chép CSV");
  }
  filters.forEach((name, i) => {
    const btn = document.createElement("button");
    btn.textContent =
      name +
      " · " +
      (i ? data.filter((r) => r[3] === name).length : data.length);
    btn.onclick = () => draw(i);
    $(".filters").append(btn);
  });
  if (removed !== undefined)
    $(".filters").textContent =
      t("Duplicate rows removed", "Số dòng trùng đã xóa") + " · " + removed;
  draw();
  $("#save").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob(["\ufeff", exportCSV([head, ...selected])], {
        type: "text/csv;charset=utf-8",
      }),
    );
    a.download = "kns-" + key + ".csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  };
  $("#copy").onclick = async () => {
    try {
      await navigator.clipboard.writeText(exportCSV([head, ...selected]));
      $("#copy").textContent = t("Copied", "Đã chép");
    } catch {
      $("#copy").textContent = t("Use download", "Hãy tải tệp");
    }
  };
  box.scrollIntoView({ block: "nearest" });
}
function calculator() {
  const profit = key === "profit";
  const fields = [
    t("Selling price per unit", "Giá bán mỗi đơn"),
    t("Cost per unit", "Giá vốn mỗi đơn"),
    t("Platform fee (%)", "Phí nền tảng (%)"),
    t("Shipping & other costs per unit", "Vận chuyển và phí khác mỗi đơn"),
    profit
      ? t("Ad spend per unit", "Quảng cáo mỗi đơn")
      : t("Monthly fixed costs", "Chi phí cố định mỗi tháng"),
  ];
  const values = drafts[key] || [
    200000,
    100000,
    10,
    15000,
    profit ? 20000 : 3250000,
    "VND",
  ];
  $("#work").innerHTML =
    `<div class="row apart actions"><h2>${t("Sales assumptions", "Giả định bán hàng")}</h2>
  <button class="link" id="reset">${icon("reset")}${t("Reset", "Đặt lại")}</button></div>
  <div class="grid calc">${fields.map((label, i) => `<label>${label}<input type="number" min="0" max="${i === 2 ? 100 : 1e13}" step="any"></label>`).join("")}
  <label>${t("Currency (no conversion)", "Đơn vị (không quy đổi)")}<select id="currency">${["VND", "USD", "EUR", "GBP", "JPY", "SGD", "AUD", "CAD", "INR"].map((c) => "<option>" + c + "</option>").join("")}</select></label></div>
  <div id="error" role="alert"></div>`;
  $("#tip").textContent = t(
    "Illustrative estimates before taxes. Enter all costs in one currency.",
    "Ước tính trước thuế. Sử dụng cùng một đơn vị tiền cho mọi chi phí.",
  );
  const inputs = [...document.querySelectorAll(".calc input")];
  inputs.forEach((el, i) => (el.value = values[i]));
  $("#currency").value = values[5];
  const calculate = () => {
    $("#error").textContent = "";
    const currency = $("#currency").value;
    drafts[key] = [...inputs.map((el) => el.value), currency];
    const [price, cost, fee, other, last] = inputs.map(
      (el) => el.valueAsNumber,
    );
    const box = $("#result");
    if (!price || inputs.some((el) => el.value === "" || !el.validity.valid)) {
      box.hidden = true;
      $("#error").textContent = t(
        "Enter a positive price, non-negative costs and a fee from 0 to 100%.",
        "Giá bán phải dương, chi phí không âm và phí từ 0 đến 100%.",
      );
      return;
    }
    const money = (n) =>
      n.toLocaleString(vi ? "vi-VN" : "en-US", { style: "currency", currency });
    const margin = price - cost - other - (price * fee) / 100;
    const net = margin - last;
    const ratio = last / margin;
    const units =
      last === 0
        ? 0
        : Math.max(1, Math.ceil(ratio - Math.abs(ratio) * Number.EPSILON));
    box.hidden = false;
    box.innerHTML = `<h2>${profit ? t("Profit per unit", "Lợi nhuận mỗi đơn") : t("Orders to break even", "Số đơn để hòa vốn")}</h2>`;
    const total = document.createElement("p");
    total.className = "total";
    total.textContent = profit
      ? money(net)
      : (margin <= 0 && last > 0) || !Number.isSafeInteger(units)
        ? t("Not achievable", "Không thể hòa vốn")
        : units.toLocaleString(vi ? "vi-VN" : "en-US");
    const detail = document.createElement("p");
    detail.textContent = profit
      ? t("Profit margin ", "Biên lợi nhuận ") +
        ((net / price) * 100).toFixed(2) +
        "% · " +
        t("Platform fee ", "Phí nền tảng ") +
        money((price * fee) / 100)
      : t("Contribution per unit ", "Lãi góp mỗi đơn ") + money(margin);
    box.append(total, detail);
  };
  $(".calc").oninput = calculate;
  $("#reset").onclick = () => {
    delete drafts[key];
    show();
  };
  calculate();
}
window.addEventListener("hashchange", show);
show();
