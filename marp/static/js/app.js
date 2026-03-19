/**
 * Marp Slide Editor — app.js
 * 動作概要:
 *   - スライドカードの追加・削除
 *   - テキスト入力に応じたリアルタイムプレビュー（300ms デバウンス）
 *   - テーマ切り替え時に全カードを再レンダリング
 *   - Markdown ファイル読み込み (--- 区切りでスライド分割)
 *   - Markdown / PDF エクスポート
 */

"use strict";

// ============================================================
// State
// ============================================================
let slideIdCounter = 0;

// ============================================================
// DOM References
// ============================================================
const slideList = document.getElementById("slide-list");
const slideCardTemplate = document.getElementById("slide-card-template");
const addSlideBtn = document.getElementById("add-slide-btn");
const exportMdBtn = document.getElementById("export-md-btn");
const exportPdfBtn = document.getElementById("export-pdf-btn");
const mdFileInput = document.getElementById("md-file-input");
const themeSelect = document.getElementById("theme-select");

// ============================================================
// Utility
// ============================================================

/** デバウンス */
function debounce(fn, delay) {
  let timer = null;
  return function (...args) {
    clearTimeout(timer);
    timer = setTimeout(() => fn.apply(this, args), delay);
  };
}

/** 現在のテーマを返す */
function currentTheme() {
  return themeSelect.value;
}

/** 全カードのインデックスラベルを更新 */
function refreshLabels() {
  const cards = slideList.querySelectorAll(".slide-card");
  cards.forEach((card, idx) => {
    card.querySelector(".slide-label").textContent = `スライド ${idx + 1}`;
  });
}

/** iframe をペイン内にスケールして中央に表示する
 *  transform-origin: top left を前提に translate + scale で位置調整 */
function scaleIframe(iframe) {
  const pane = iframe.closest(".preview-pane");
  if (!pane) return;
  const paneW = pane.clientWidth;
  const paneH = pane.clientHeight;
  const scale = Math.min(paneW / 1280, paneH / 960);
  const scaledW = 1280 * scale;
  const scaledH = 960 * scale;
  const tx = (paneW - scaledW) / 2;
  const ty = (paneH - scaledH) / 2;
  iframe.style.transform = `translate(${tx}px, ${ty}px) scale(${scale})`;
}

// ============================================================
// Render Preview
// ============================================================

async function renderPreview(card) {
  const textarea = card.querySelector(".slide-textarea");
  const iframe = card.querySelector(".preview-iframe");
  const loading = card.querySelector(".preview-loading");

  const markdown = textarea.value;
  const theme = currentTheme();

  loading.style.display = "block";

  try {
    const res = await fetch("/api/render", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ markdown, theme }),
    });
    const data = await res.json();
    if (data.ok) {
      // srcdoc だと marp の CSS/JS が動作しないため Blob URL 経由で表示
      const blob = new Blob([data.html], { type: "text/html" });
      if (iframe._blobUrl) URL.revokeObjectURL(iframe._blobUrl);
      iframe._blobUrl = URL.createObjectURL(blob);
      iframe.onload = () => scaleIframe(iframe);
      iframe.src = iframe._blobUrl;
    } else {
      const errHtml = `<pre style="color:red;padding:16px;font-family:monospace">${escapeHtml(data.error)}</pre>`;
      const errBlob = new Blob([errHtml], { type: "text/html" });
      if (iframe._blobUrl) URL.revokeObjectURL(iframe._blobUrl);
      iframe._blobUrl = URL.createObjectURL(errBlob);
      iframe.src = iframe._blobUrl;
    }
  } catch (err) {
    const errHtml = `<pre style="color:red;padding:16px;font-family:monospace">通信エラー: ${escapeHtml(String(err))}</pre>`;
    const errBlob = new Blob([errHtml], { type: "text/html" });
    if (iframe._blobUrl) URL.revokeObjectURL(iframe._blobUrl);
    iframe._blobUrl = URL.createObjectURL(errBlob);
    iframe.src = iframe._blobUrl;
  } finally {
    loading.style.display = "none";
  }
}

function escapeHtml(str) {
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// ============================================================
// Add / Remove Slide
// ============================================================

function addSlide(content = "") {
  const id = ++slideIdCounter;
  const clone = slideCardTemplate.content.cloneNode(true);
  const card = clone.querySelector(".slide-card");
  card.dataset.id = id;

  const textarea = card.querySelector(".slide-textarea");
  textarea.value = content;

  const deleteBtn = card.querySelector(".delete-btn");
  deleteBtn.addEventListener("click", () => {
    card.remove();
    refreshLabels();
  });

  // デバウンス付きリアルタイムプレビュー
  const debouncedRender = debounce(() => renderPreview(card), 300);
  textarea.addEventListener("input", debouncedRender);

  slideList.appendChild(card);
  refreshLabels();

  // 初回レンダリング
  renderPreview(card);

  // スクロールして最新カードを表示
  card.scrollIntoView({ behavior: "smooth", block: "center" });
}

// ============================================================
// Render All
// ============================================================

function renderAllPreviews() {
  slideList.querySelectorAll(".slide-card").forEach((card) => {
    renderPreview(card);
  });
}

// ============================================================
// Load Markdown
// ============================================================

function loadMarkdownText(text) {
  // フロントマター (--- ... ---) を取り除く
  let body = text.trimStart();
  const fmMatch = body.match(/^---[\r\n][\s\S]*?[\r\n]---[\r\n]?/);
  if (fmMatch) {
    body = body.slice(fmMatch[0].length).trimStart();
  }

  // "---" でスライドを分割
  const slides = body.split(/\n---\n/).map((s) => s.trim()).filter((s) => s.length > 0);

  // 既存カードを全削除
  slideList.innerHTML = "";
  slideIdCounter = 0;

  if (slides.length === 0) {
    addSlide(text.trim());
  } else {
    slides.forEach((s) => addSlide(s));
  }
}

// ============================================================
// Export Markdown
// ============================================================

function exportMarkdown() {
  const slides = getSlideContents();
  const theme = currentTheme();
  fetch("/api/export/markdown", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ slides, theme }),
  })
    .then((res) => {
      if (!res.ok) throw new Error("エクスポート失敗");
      return res.blob();
    })
    .then((blob) => downloadBlob(blob, "slides.md"))
    .catch((err) => alert("Markdown エクスポートエラー: " + err));
}

// ============================================================
// Export PDF
// ============================================================

function exportPDF() {
  const slides = getSlideContents();
  const theme = currentTheme();
  exportPdfBtn.disabled = true;
  exportPdfBtn.textContent = "⏳ 生成中...";

  fetch("/api/export/pdf", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ slides, theme }),
  })
    .then((res) => {
      if (!res.ok) return res.json().then((d) => { throw new Error(d.error || "PDF 生成失敗"); });
      return res.blob();
    })
    .then((blob) => downloadBlob(blob, "slides.pdf"))
    .catch((err) => alert("PDF エクスポートエラー: " + err))
    .finally(() => {
      exportPdfBtn.disabled = false;
      exportPdfBtn.textContent = "📄 PDF 出力";
    });
}

// ============================================================
// Helpers
// ============================================================

function getSlideContents() {
  return Array.from(slideList.querySelectorAll(".slide-textarea")).map((t) => t.value);
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

// ============================================================
// Event Listeners
// ============================================================

addSlideBtn.addEventListener("click", () => addSlide());

exportMdBtn.addEventListener("click", exportMarkdown);

exportPdfBtn.addEventListener("click", exportPDF);

mdFileInput.addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (ev) => loadMarkdownText(ev.target.result);
  reader.readAsText(file, "utf-8");
  // 同じファイルを再選択できるようにリセット
  e.target.value = "";
});

themeSelect.addEventListener("change", renderAllPreviews);

// iframe のサイズ変更対応
window.addEventListener("resize", () => {
  slideList.querySelectorAll(".preview-iframe").forEach((iframe) => scaleIframe(iframe));
});

// ============================================================
// Init — 起動時に空スライドを 1 枚追加
// ============================================================

addSlide();
