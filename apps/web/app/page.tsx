"use client";

import { useEffect, useRef, useState } from "react";
import { AlertCircle, Barcode, Check, Clock, Copy, FileText, Loader2, Search, Send, Upload, X } from "lucide-react";
import JsBarcode from "jsbarcode";

type PipelineEvent = { stage: string; status: string; detail?: string | null; score?: number | null; latency_ms?: number | null };
type Candidate = { barcode: string; barcode_type?: string | null; valid_checksum?: boolean | null; score: number; score_breakdown?: Record<string, number> | null; source: string; source_title?: string | null; source_url?: string | null; product_name?: string | null };
type LookupResponse = { mode: string; product_name: string; query?: string | null; barcode: string | null; confidence: number; candidates: Candidate[]; status: string; source: string; pipeline: PipelineEvent[]; notes?: string | null; raw_model_output?: Record<string, unknown> | null };
type CompareResponse = { product_name: string; query?: string | null; results: LookupResponse[] };
type InvoiceLineResult = { line_number: number; product_name: string; quantity?: string | null; unit_price?: string | null; line_total?: string | null; existing_barcode?: string | null; existing_seller_id?: string | null; found_barcode?: string | null; found_confidence: number; found_status: string; found_source?: string | null; candidates?: unknown[]; pipeline?: unknown[]; raw_model_output?: Record<string, unknown> | null };
type InvoiceLookupResponse = { invoice: Record<string, string | null>; lines: InvoiceLineResult[]; mode_used: string; query_word_used: string; summary: Record<string, number> };

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:9000";
const MODES = ["rule_based", "deepseek_judge", "openrouter_web_search", "qwen_web_search"];
const MODE_LABELS: Record<string, string> = {
  rule_based: "Kural Tabanlı",
  deepseek_judge: "DeepSeek Yargıç",
  openrouter_web_search: "OpenRouter Web Arama",
  qwen_web_search: "Qwen Web Arama",
};

function pct(v: number) { return `${Math.round(v * 100)}%`; }

function detectBarcodeFormat(value: string, barcodeType?: string | null): string {
  if (barcodeType) {
    const t = barcodeType.toUpperCase().replace(/[^A-Z0-9]/g, "");
    if (t === "EAN13" || t === "EAN-13") return "EAN13";
    if (t === "EAN8" || t === "EAN-8") return "EAN8";
    if (t === "UPCA" || t === "UPC" || t === "UPC_A") return "UPC";
    if (t === "UPCE" || t === "UPC_E") return "UPCE";
  }
  const digits = value.replace(/\D/g, "");
  if (digits.length === 13) return "EAN13";
  if (digits.length === 8) return "EAN8";
  if (digits.length === 12) return "UPC";
  return "CODE128";
}

function BarcodeVisual({ value, barcodeType }: { value: string; barcodeType?: string | null }) {
  const svgRef = useRef<SVGSVGElement>(null);
  useEffect(() => {
    if (svgRef.current && value) {
      const opts = {
        lineColor: "#27251E",
        background: "transparent",
        width: 2,
        height: 60,
        displayValue: true,
        fontSize: 14,
        font: "monospace",
        margin: 4,
      };
      const format = detectBarcodeFormat(value, barcodeType);
      try {
        JsBarcode(svgRef.current, value, { ...opts, format });
      } catch {
        try {
          JsBarcode(svgRef.current, value, { ...opts, format: "CODE128" });
        } catch {
          // Cannot render this value at all
        }
      }
    }
  }, [value, barcodeType]);
  if (!value) return null;
  return (
    <div className="flex flex-col items-center">
      <svg ref={svgRef} className="w-full max-w-[280px]" />
    </div>
  );
}

function ConfidenceBar({ value }: { value: number }) {
  const percentage = Math.round(value * 100);
  return (
    <div className="mt-3">
      <div className="mb-1 flex items-center justify-between text-[12px]">
        <span className="text-[#72706B]">Güven</span>
        <span className="font-medium text-[#27251E]">{percentage}%</span>
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-white">
        <div className="h-full rounded-full bg-[#27251E] transition-all duration-700 ease-out" style={{ width: `${percentage}%` }} />
      </div>
    </div>
  );
}

function PipelineStep({ event }: { event: PipelineEvent }) {
  const statusIcon = (() => {
    const s = event.status.toLowerCase();
    if (s.includes("success") || s.includes("ok")) return <Check className="h-3.5 w-3.5 text-[#27251E]" />;
    if (s.includes("fail") || s.includes("error")) return <X className="h-3.5 w-3.5 text-[#92918B]" />;
    if (s.includes("process") || s.includes("run") || s.includes("ing")) return <Loader2 className="h-3.5 w-3.5 animate-spin text-[#72706B]" />;
    return <Clock className="h-3.5 w-3.5 text-[#92918B]" />;
  })();
  return (
    <div className="flex items-start gap-3 border-b border-[#92918B]/20 px-3 py-2 text-[14px] last:border-b-0">
      <div className="mt-0.5 shrink-0">{statusIcon}</div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center justify-between">
          <span className="text-[#27251E]">{event.stage}</span>
          <span className="text-[12px] text-[#72706B]">{event.status}</span>
        </div>
        {event.detail && <div className="mt-1 text-[12px] text-[#92918B]">{event.detail}</div>}
        {event.latency_ms != null && <div className="mt-1 text-[12px] text-[#92918B]">{event.latency_ms}ms</div>}
      </div>
    </div>
  );
}

function ModelOutput({ raw }: { raw: Record<string, unknown> | null | undefined }) {
  if (!raw) return null;
  const barcode = raw.barcode as string | undefined;
  const confidence = raw.confidence as number | undefined;
  const sourceTitle = raw.source_title as string | undefined;
  const barcodeType = raw.barcode_type as string | undefined;
  const status = raw.status as string | undefined;
  const reason = raw.reason as string | undefined;
  const citations = raw._citations as Array<{ url: string; title: string }> | undefined;
  const reasoning = raw._reasoning as string | undefined;
  return (
    <div className="mt-4 rounded-lg border border-[#92918B]/20">
      <div className="border-b border-[#92918B]/20 bg-[#FAF8F5] px-3 py-2 text-[12px] text-[#72706B]">Model Çıktısı</div>
      <div className="px-3 py-3">
        <div className="grid grid-cols-2 gap-2 text-[12px]">
          {barcode !== undefined && <div><span className="text-[#72706B]">Barkod</span><div className="font-medium text-[#27251E]">{barcode || "—"}</div></div>}
          {barcodeType !== undefined && <div><span className="text-[#72706B]">Tip</span><div className="font-medium text-[#27251E]">{barcodeType}</div></div>}
          {confidence !== undefined && <div><span className="text-[#72706B]">Güven</span><div className="font-medium text-[#27251E]">{Math.round(confidence * 100)}%</div></div>}
          {status !== undefined && <div><span className="text-[#72706B]">Durum</span><div className="font-medium text-[#27251E]">{status}</div></div>}
          {sourceTitle !== undefined && <div className="col-span-2"><span className="text-[#72706B]">Kaynak</span><div className="font-medium text-[#27251E]">{sourceTitle || "—"}</div></div>}
          {reason !== undefined && <div className="col-span-2"><span className="text-[#72706B]">Sebep</span><div className="font-medium text-[#27251E]">{reason}</div></div>}
        </div>
        {citations && citations.length > 0 && (
          <div className="mt-3 border-t border-[#92918B]/20 pt-2">
            <div className="mb-1 text-[12px] text-[#72706B]">Kaynaklar</div>
            <div className="space-y-1">
              {citations.map((c, i) => (
                <a key={i} href={c.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-2 text-[12px] text-[#27251E] hover:underline">
                  <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[#FAF8F5] text-[10px] text-[#72706B]">{i + 1}</span>
                  <span className="truncate">{c.title || c.url}</span>
                </a>
              ))}
            </div>
          </div>
        )}
        {reasoning && (
          <div className="mt-3 border-t border-[#92918B]/20 pt-2">
            <div className="mb-1 text-[12px] text-[#72706B]">Düşünce Zinciri</div>
            <div className="max-h-[180px] overflow-auto whitespace-pre-wrap rounded bg-[#FAF8F5] p-2 text-[12px] leading-5 text-[#27251E]">{reasoning}</div>
          </div>
        )}
      </div>
    </div>
  );
}

function Result({ result }: { result: LookupResponse }) {
  const maxScore = result.candidates.length > 0 ? Math.max(...result.candidates.map((c) => c.score)) : 1;
  const [selectedBarcode, setSelectedBarcode] = useState<string | null>(result.barcode);
  const [confirmStatus, setConfirmStatus] = useState<"idle" | "sending" | "sent" | "error">("idle");
  const [confirmMessage, setConfirmMessage] = useState<string | null>(null);
  const selectedCandidate = result.candidates.find((c) => c.barcode === selectedBarcode);
  const displayBarcode = selectedBarcode || result.barcode;
  const displayBarcodeType = selectedCandidate?.barcode_type || result.candidates[0]?.barcode_type || (result.raw_model_output?.barcode_type as string | undefined);
  const displayConfidence = selectedCandidate?.score ?? result.confidence;
  const isUserSelected = selectedBarcode !== null && selectedBarcode !== result.barcode;

  async function confirmLookup() {
    setConfirmStatus("sending");
    try {
      const res = await fetch(`${API_URL}/confirm/lookup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          product_name: result.product_name,
          selected_barcode: displayBarcode,
          mode_used: result.mode,
          query_word: result.query,
          confidence: displayConfidence,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setConfirmStatus("sent");
      setConfirmMessage(data.message);
    } catch (e) {
      setConfirmStatus("error");
      setConfirmMessage(e instanceof Error ? e.message : "Gönderilemedi");
    }
  }

  return (
    <div className="fade-in rounded-2xl border border-[#92918B]/20 bg-white p-4">
      <div className="mb-4 flex items-center gap-2 text-[12px] text-[#72706B]">
        <span>{result.mode}</span>
        <span className="rounded-full bg-[#FAF8F5] px-2 py-[2px]">{result.source}</span>
        <span>{result.status}</span>
        {isUserSelected && <span className="rounded-full bg-green-100 px-2 py-[2px] text-green-700">Kullanıcı Seçimi</span>}
      </div>
      <div className="rounded-xl bg-[#FAF8F5] p-5 text-center">
        {displayBarcode ? (
          <BarcodeVisual value={displayBarcode} barcodeType={displayBarcodeType} />
        ) : (
          <>
            <Barcode className="mx-auto mb-3 h-7 w-7 text-[#92918B]" />
            <div className="text-[16px] font-medium tracking-wide text-[#27251E]">Barkod bulunamadı</div>
          </>
        )}
        <div className="mt-1 text-[12px] text-[#72706B]">Barkod</div>
        {displayBarcode && (
          <div className={`mt-1 text-[14px] font-medium tracking-wide ${isUserSelected ? "text-green-700" : "text-[#27251E]"}`}>{displayBarcode}</div>
        )}
        <ConfidenceBar value={displayConfidence} />
        {displayBarcode && (
          <button
            className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1 text-[12px] text-[#27251E] transition-colors hover:bg-[#FAF8F5]"
            onClick={() => navigator.clipboard.writeText(displayBarcode || "")}
          >
            <Copy className="h-3 w-3" /> Kopyala
          </button>
        )}
        <button
          onClick={confirmLookup}
          disabled={confirmStatus === "sending" || confirmStatus === "sent"}
          className={`mt-3 inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[12px] transition-colors ${
            confirmStatus === "sent"
              ? "bg-green-100 text-green-700"
              : confirmStatus === "error"
              ? "bg-red-100 text-red-700"
              : "bg-[#27251E] text-white hover:bg-[#3a3832]"
          } disabled:opacity-60`}
        >
          {confirmStatus === "sending" ? <Loader2 className="h-3 w-3 animate-spin" /> : <Send className="h-3 w-3" />}
          {confirmStatus === "sent" ? "Gönderildi" : confirmStatus === "error" ? "Hata" : "Onayla ve Gönder"}
        </button>
        {confirmMessage && (
          <div className={`mt-2 text-[12px] ${confirmStatus === "error" ? "text-red-600" : "text-green-600"}`}>{confirmMessage}</div>
        )}
      </div>
      {result.query && (
        <div className="mt-4 rounded-lg bg-[#FAF8F5] p-3">
          <div className="mb-1 text-[12px] text-[#72706B]">Sorgu</div>
          <div className="text-[14px] text-[#27251E]">{result.query}</div>
        </div>
      )}
      {result.notes && (
        <div className="mt-4 rounded-lg bg-[#FAF8F5] p-3">
          <div className="mb-1 text-[12px] text-[#72706B]">Notlar</div>
          <div className="text-[14px] text-[#27251E]">{result.notes}</div>
        </div>
      )}
      <div className="mt-4 rounded-lg border border-[#92918B]/20">
        <div className="border-b border-[#92918B]/20 bg-[#FAF8F5] px-3 py-2 text-[12px] text-[#72706B]">Süreç</div>
        {result.pipeline.map((e, i) => <PipelineStep key={i} event={e} />)}
      </div>
      {result.candidates.length > 0 && (
        <div className="mt-4 rounded-lg border border-[#92918B]/20">
          <div className="border-b border-[#92918B]/20 bg-[#FAF8F5] px-3 py-2 text-[12px] text-[#72706B]">Adaylar — doğru barkodu seçin</div>
          {result.candidates.map((c, i) => {
            const isSelected = selectedBarcode === c.barcode;
            return (
              <button
                key={c.barcode}
                onClick={() => setSelectedBarcode(c.barcode)}
                className={`flex w-full items-center gap-3 px-3 py-2 text-left transition-colors ${
                  isSelected ? "bg-green-50" : "hover:bg-[#FAF8F5]"
                } ${i < result.candidates.length - 1 ? "border-b border-[#92918B]/10" : ""}`}
              >
                <span className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[10px] ${isSelected ? "bg-green-200 text-green-800" : "bg-[#FAF8F5] text-[#72706B]"}`}>
                  {isSelected ? <Check className="h-3 w-3" /> : i + 1}
                </span>
                <span className={`min-w-[120px] font-mono text-[14px] ${isSelected ? "font-semibold text-green-800" : "text-[#27251E]"}`}>{c.barcode}</span>
                <span className="text-[12px] text-[#72706B]">{c.barcode_type}</span>
                {c.valid_checksum && <span className="text-[12px] text-green-600">✓ Kontrol</span>}
                <div className="ml-auto flex w-[100px] items-center gap-2">
                  <div className="h-1.5 flex-1 rounded-full bg-[#E5E4E0]">
                    <div className="h-1.5 rounded-full bg-[#27251E]" style={{ width: pct(c.score / maxScore) }} />
                  </div>
                  <span className="w-8 text-right text-[11px] text-[#72706B]">{pct(c.score)}</span>
                </div>
              </button>
            );
          })}
          <button
            onClick={() => setSelectedBarcode(null)}
            className={`flex w-full items-center gap-3 px-3 py-2 text-left transition-colors ${selectedBarcode === null ? "bg-red-50" : "hover:bg-[#FAF8F5]"}`}
          >
            <span className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[10px] ${selectedBarcode === null ? "bg-red-200 text-red-800" : "bg-[#FAF8F5] text-[#72706B]"}`}>
              {selectedBarcode === null ? <Check className="h-3 w-3" /> : "—"}
            </span>
            <span className={`text-[14px] ${selectedBarcode === null ? "font-semibold text-red-700" : "text-[#92918B]"}`}>Barkod yok / Eşleşme yok</span>
          </button>
        </div>
      )}
      <ModelOutput raw={result.raw_model_output} />
    </div>
  );
}

export default function Home() {
  const [productName, setProductName] = useState("");
  const [queryWord, setQueryWord] = useState("");
  const [mode, setMode] = useState("openrouter_web_search");
  const [compare, setCompare] = useState(false);
  const [results, setResults] = useState<LookupResponse[]>([]);
  const [raw, setRaw] = useState<unknown>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"search" | "invoice">("search");
  const [invoiceFile, setInvoiceFile] = useState<File | null>(null);
  const [invoiceLoading, setInvoiceLoading] = useState(false);
  const [invoiceError, setInvoiceError] = useState<string | null>(null);
  const [invoiceResult, setInvoiceResult] = useState<InvoiceLookupResponse | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedBarcodes, setSelectedBarcodes] = useState<Record<number, string | null>>({});
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());
  const [invoiceConfirmStatus, setInvoiceConfirmStatus] = useState<"idle" | "sending" | "sent" | "error">("idle");
  const [invoiceConfirmMessage, setInvoiceConfirmMessage] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then((r) => r.json())
      .then((data) => {
        if (data.default_mode) setMode(data.default_mode);
      })
      .catch(() => {});
  }, []);

  async function run() {
    setLoading(true);
    setError(null);
    try {
      const url = compare ? `${API_URL}/compare` : `${API_URL}/lookup`;
      const body = compare
        ? JSON.stringify({ product_name: productName, query_word: queryWord, modes: MODES })
        : JSON.stringify({ product_name: productName, query_word: queryWord, mode });
      const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(`API ${res.status}: ${text.slice(0, 200)}`);
      }
      const data = await res.json();
      if (compare) {
        setResults((data as CompareResponse).results);
        setRaw(data);
      } else {
        setResults([data as LookupResponse]);
        setRaw(data);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function uploadInvoice() {
    if (!invoiceFile) return;
    setInvoiceLoading(true);
    setInvoiceError(null);
    setSelectedBarcodes({});
    setExpandedRows(new Set());
    try {
      const formData = new FormData();
      formData.append("file", invoiceFile);
      formData.append("mode", mode);
      formData.append("query_word", queryWord);
      const res = await fetch(`${API_URL}/invoice/lookup`, { method: "POST", body: formData });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(`API ${res.status}: ${text.slice(0, 200)}`);
      }
      const data = await res.json();
      setInvoiceResult(data as InvoiceLookupResponse);
      setRaw(data);
      // Pre-select top candidate for each line
      const initialSelections: Record<number, string | null> = {};
      (data as InvoiceLookupResponse).lines.forEach((line) => {
        initialSelections[line.line_number] = line.found_barcode || null;
      });
      setSelectedBarcodes(initialSelections);
    } catch (e) {
      setInvoiceError(e instanceof Error ? e.message : String(e));
    } finally {
      setInvoiceLoading(false);
    }
  }

  function selectBarcode(lineNumber: number, barcode: string | null) {
    setSelectedBarcodes((prev) => ({ ...prev, [lineNumber]: barcode }));
  }

  async function confirmInvoice() {
    if (!invoiceResult) return;
    setInvoiceConfirmStatus("sending");
    try {
      const selections = invoiceResult.lines.map((line) => ({
        line_number: line.line_number,
        product_name: line.product_name,
        selected_barcode: selectedBarcodes[line.line_number] ?? line.found_barcode ?? null,
        existing_barcode: line.existing_barcode || null,
        quantity: line.quantity || null,
        unit_price: line.unit_price || null,
      }));
      const res = await fetch(`${API_URL}/confirm/invoice`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          invoice_id: invoiceResult.invoice.invoice_id,
          supplier_name: invoiceResult.invoice.supplier_name,
          customer_name: invoiceResult.invoice.customer_name,
          selections,
          mode_used: invoiceResult.mode_used,
          query_word_used: invoiceResult.query_word_used,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setInvoiceConfirmStatus("sent");
      setInvoiceConfirmMessage(data.message);
    } catch (e) {
      setInvoiceConfirmStatus("error");
      setInvoiceConfirmMessage(e instanceof Error ? e.message : "Gönderilemedi");
    }
  }

  function toggleExpandedRow(lineNumber: number) {
    setExpandedRows((prev) => {
      const next = new Set(prev);
      if (next.has(lineNumber)) {
        next.delete(lineNumber);
      } else {
        next.add(lineNumber);
      }
      return next;
    });
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragOver(false);
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      setInvoiceFile(files[0]);
    }
  }

  function handleFileSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const files = e.target.files;
    if (files && files.length > 0) {
      setInvoiceFile(files[0]);
    }
  }

  return <main className="min-h-screen bg-white text-black">
    <div className="grid min-h-screen grid-cols-[260px_1fr]">
      <aside className="border-r border-[#92918B]/20 p-4">
        <div className="mb-8 flex items-center gap-2 px-3"><div className="flex h-7 w-7 items-center justify-center rounded-lg bg-black text-white"><Barcode className="h-4 w-4" /></div><div><div className="text-[14px] font-medium">barkod</div><div className="text-[12px] text-[#72706B]">çevrimiçi arama</div></div></div>
        <div className="space-y-1">{MODES.map((m) => <button key={m} onClick={() => setMode(m)} className={`w-full rounded-lg px-3 py-1 text-left text-[16px] ${mode === m ? "bg-[#FAF8F5] text-[#000000]" : "text-[#27251E] hover:bg-[#FAF8F5]"}`}>{MODE_LABELS[m]}{mode === m && <Check className="float-right mt-1 h-3 w-3" />}</button>)}</div>
      </aside>
      <section className="p-8">
        <div className="mx-auto max-w-5xl">
          <div className="mb-8 flex items-center justify-between"><div className="text-[14px] text-[#72706B]">API: {API_URL}</div><button className={`rounded-full px-2 py-0.5 text-[14px] ${compare ? "bg-[#27251E] text-white" : "bg-transparent text-[#92918B]"}`} onClick={() => setCompare(!compare)}>{compare ? "Karşılaştırma açık" : "Karşılaştırma kapalı"}</button></div>
          <div className="mb-8 text-center"><div className="mb-3 inline-flex items-center gap-2 rounded-full bg-[#FAF8F5] px-3 py-1 text-[12px]"><Search className="h-3 w-3" /> Çevrimiçi barkod arama</div><h1 className="m-0 text-[42px] font-medium leading-none tracking-[-0.04em]">Ürün barkodu ara</h1><p className="mx-auto mt-3 max-w-xl text-[16px] leading-6 text-[#72706B]">Varsayılan mod DeepSeek Yargıçtır. e-Fatura XML yükleyerek tüm ürünlerin barkodlarını otomatik bulabilirsiniz.</p></div>
          <div className="mx-auto max-w-3xl">
            <div className="mb-3 flex gap-1 rounded-lg bg-[#FAF8F5] p-1">
              <button onClick={() => setActiveTab("search")} className={`flex-1 rounded-md px-3 py-1.5 text-[14px] ${activeTab === "search" ? "bg-white text-[#27251E] shadow-sm" : "text-[#72706B] hover:text-[#27251E]"}`}>
                <Search className="mr-1 inline h-3.5 w-3.5" />Tekli Arama
              </button>
              <button onClick={() => setActiveTab("invoice")} className={`flex-1 rounded-md px-3 py-1.5 text-[14px] ${activeTab === "invoice" ? "bg-white text-[#27251E] shadow-sm" : "text-[#72706B] hover:text-[#27251E]"}`}>
                <FileText className="mr-1 inline h-3.5 w-3.5" />e-Fatura Yükle
              </button>
            </div>
            {activeTab === "search" ? (
              <div className="rounded-lg bg-[#FAF8F5] p-3">
                <div className="flex items-center gap-3"><Search className="h-5 w-5 text-[#72706B]" /><input className="min-h-[48px] flex-1 border-0 bg-transparent pl-4 pr-3 text-[16px] outline-none" placeholder="DORE SADE KRE.DOL.ÇİK.BİSK.86Gx24" value={productName} onChange={(e) => setProductName(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); void run(); } }} /><button className="flex h-9 w-9 items-center justify-center rounded-full bg-[#27251E] text-white" onClick={() => void run()} disabled={loading}>{loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}</button></div>
                <div className="mt-3 flex flex-col gap-2 border-t border-[#92918B]/20 pt-3">
                  <div className="flex items-center gap-2">
                    <span className="rounded-full bg-[#27251E] px-2 py-0.5 text-[12px] text-white">{compare ? "Tümünü karşılaştır" : MODE_LABELS[mode]}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <label className="shrink-0 text-[12px] text-[#72706B]">Ürünü nasıl arayalım?</label>
                    <input className="flex-1 rounded-md border border-[#92918B]/20 bg-white px-2 py-1 text-[14px] text-[#27251E] outline-none focus:border-[#27251E]" value={queryWord} onChange={(e) => setQueryWord(e.target.value)} placeholder="barkodu nedir" />
                  </div>
                  {productName && (
                    <div className="text-[11px] text-[#92918B]">
                      Arama: <span className="text-[#27251E] font-medium">{productName} {queryWord || "barkodu nedir"}</span>
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="rounded-lg bg-[#FAF8F5] p-3">
                <div className="mb-3 flex items-center gap-2">
                  <label className="shrink-0 text-[12px] text-[#72706B]">Arama modeli:</label>
                  <select
                    value={mode}
                    onChange={(e) => setMode(e.target.value)}
                    className="flex-1 rounded-md border border-[#92918B]/20 bg-white px-2 py-1 text-[14px] text-[#27251E] outline-none focus:border-[#27251E]"
                  >
                    {MODES.map((m) => (
                      <option key={m} value={m}>{MODE_LABELS[m]}</option>
                    ))}
                  </select>
                </div>
                <div
                  onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                  onDragLeave={() => setDragOver(false)}
                  onDrop={handleDrop}
                  onClick={() => fileInputRef.current?.click()}
                  className={`cursor-pointer rounded-lg border-2 border-dashed ${dragOver ? "border-[#27251E] bg-white" : "border-[#92918B]/30"} p-8 text-center transition-colors`}
                >
                  <Upload className="mx-auto mb-2 h-8 w-8 text-[#92918B]" />
                  <div className="text-[14px] text-[#27251E]">e-Fatura XML dosyasını sürükleyin veya tıklayın</div>
                  <div className="mt-1 text-[12px] text-[#72706B]">UBL formatında .xml dosyaları desteklenir</div>
                  <input ref={fileInputRef} type="file" accept=".xml" className="hidden" onChange={handleFileSelect} />
                </div>
                {invoiceFile && (
                  <div className="mt-3 flex items-center gap-2 rounded-md border border-[#92918B]/20 bg-white px-3 py-2">
                    <FileText className="h-4 w-4 text-[#72706B]" />
                    <span className="flex-1 text-[14px] text-[#27251E]">{invoiceFile.name}</span>
                    <span className="text-[12px] text-[#92918B]">{(invoiceFile.size / 1024).toFixed(1)} KB</span>
                    <button onClick={(e) => { e.stopPropagation(); setInvoiceFile(null); setInvoiceResult(null); }} className="text-[#72706B] hover:text-[#27251E]"><X className="h-4 w-4" /></button>
                  </div>
                )}
                {invoiceFile && (
                  <button
                    onClick={uploadInvoice}
                    disabled={invoiceLoading}
                    className="mt-3 flex w-full items-center justify-center gap-2 rounded-md bg-[#27251E] px-4 py-2 text-[14px] text-white hover:bg-[#3a3832] disabled:opacity-50"
                  >
                    {invoiceLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
                    {invoiceLoading ? "Barkodlar aranıyor..." : `Barkodları Bul (${MODE_LABELS[mode]})`}
                  </button>
                )}
              </div>
            )}
          </div>
          {error && (
            <div className="mx-auto mt-6 max-w-3xl rounded-lg border border-[#92918B]/30 bg-[#FAF8F5] p-4 text-[14px] text-[#27251E]">
              <div className="flex items-center gap-2 font-medium"><AlertCircle className="h-4 w-4 text-[#72706B]" /> API Hatası</div>
              <div className="mt-1">{error}</div>
            </div>
          )}
          {invoiceError && (
            <div className="mx-auto mt-6 max-w-3xl rounded-lg border border-[#92918B]/30 bg-[#FAF8F5] p-4 text-[14px] text-[#27251E]">
              <div className="flex items-center gap-2 font-medium"><AlertCircle className="h-4 w-4 text-[#72706B]" /> Fatura İşleme Hatası</div>
              <div className="mt-1">{invoiceError}</div>
            </div>
          )}
          {invoiceResult && (
            <div className="mx-auto mt-6 max-w-5xl">
              <div className="mb-4 rounded-lg border border-[#92918B]/20 bg-white p-4">
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-2 text-[16px] font-medium text-[#27251E]"><FileText className="h-5 w-5" />Fatura Özeti</div>
                  <button
                    onClick={() => { setInvoiceResult(null); setInvoiceFile(null); setSelectedBarcodes({}); setExpandedRows(new Set()); }}
                    className="flex items-center gap-1 rounded-md border border-[#92918B]/20 px-2 py-1 text-[12px] text-[#72706B] hover:border-[#27251E] hover:text-[#27251E] transition-colors"
                  >
                    <X className="h-3 w-3" />Temizle
                  </button>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[14px]">
                  <div className="text-[#72706B]">Fatura No: <span className="text-[#27251E]">{invoiceResult.invoice.invoice_id}</span></div>
                  <div className="text-[#72706B]">Tarih: <span className="text-[#27251E]">{invoiceResult.invoice.issue_date}</span></div>
                  <div className="text-[#72706B]">Gönderen: <span className="text-[#27251E]">{invoiceResult.invoice.supplier_name}</span></div>
                  <div className="text-[#72706B]">Alıcı: <span className="text-[#27251E]">{invoiceResult.invoice.customer_name}</span></div>
                  <div className="text-[#72706B]">Toplam: <span className="text-[#27251E]">{invoiceResult.invoice.total_amount} {invoiceResult.invoice.currency}</span></div>
                  <div className="text-[#72706B]">KDV: <span className="text-[#27251E]">{invoiceResult.invoice.tax_total} {invoiceResult.invoice.currency}</span></div>
                </div>
                <div className="mt-3 flex gap-2">
                  <span className="rounded-full bg-green-50 px-2 py-0.5 text-[12px] text-green-700">{invoiceResult.summary.lines_matched} Eşleşti</span>
                  <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[12px] text-amber-700">{invoiceResult.summary.lines_not_found} Bulunamadı</span>
                  <span className="rounded-full bg-blue-50 px-2 py-0.5 text-[12px] text-blue-700">{invoiceResult.summary.lines_with_existing_barcode} Mevcut Barkod</span>
                </div>
              </div>
              <div className="overflow-hidden rounded-lg border border-[#92918B]/20">
                <table className="w-full text-[14px]">
                  <thead className="bg-[#FAF8F5]">
                    <tr>
                      <th className="px-3 py-2 text-left text-[12px] text-[#72706B]">#</th>
                      <th className="px-3 py-2 text-left text-[12px] text-[#72706B]">Ürün Adı</th>
                      <th className="px-3 py-2 text-left text-[12px] text-[#72706B]">Miktar</th>
                      <th className="px-3 py-2 text-left text-[12px] text-[#72706B]">Birim Fiyat</th>
                      <th className="px-3 py-2 text-left text-[12px] text-[#72706B]">Mevcut Barkod</th>
                      <th className="px-3 py-2 text-left text-[12px] text-[#72706B]">Onaylanan Barkod</th>
                      <th className="px-3 py-2 text-left text-[12px] text-[#72706B]">Adaylar</th>
                    </tr>
                  </thead>
                  <tbody>
                    {invoiceResult.lines.map((line) => {
                      const selected = selectedBarcodes[line.line_number];
                      const isExpanded = expandedRows.has(line.line_number);
                      const candidates = (line.candidates || []) as Array<{ barcode: string; score: number; source_title?: string | null; barcode_type?: string | null; valid_checksum?: boolean | null }>;
                      return (
                        <>
                          <tr key={line.line_number} className="border-t border-[#92918B]/10 hover:bg-[#FAF8F5]/50">
                            <td className="px-3 py-2 text-[#72706B]">{line.line_number}</td>
                            <td className="px-3 py-2 text-[#27251E]">{line.product_name}</td>
                            <td className="px-3 py-2 text-[#72706B]">{line.quantity}</td>
                            <td className="px-3 py-2 text-[#72706B]">{line.unit_price}</td>
                            <td className="px-3 py-2">
                              {line.existing_barcode ? (
                                <span className="rounded-full bg-blue-50 px-2 py-0.5 text-[11px] text-blue-700">{line.existing_barcode}</span>
                              ) : (
                                <span className="text-[11px] text-[#92918B]">—</span>
                              )}
                            </td>
                            <td className="px-3 py-2">
                              {selected ? (
                                <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-mono ${selected === line.found_barcode ? "bg-green-100 text-green-800" : "bg-amber-100 text-amber-800"}`}>
                                  {selected === line.found_barcode && <Check className="h-3 w-3" />}
                                  {selected}
                                </span>
                              ) : (
                                <span className="text-[11px] text-[#92918B]">—</span>
                              )}
                            </td>
                            <td className="px-3 py-2">
                              <button
                                onClick={() => toggleExpandedRow(line.line_number)}
                                className="text-[11px] text-[#72706B] hover:text-[#27251E] underline"
                              >
                                {isExpanded ? "Gizle" : `Seç (${candidates.length})`}
                              </button>
                            </td>
                          </tr>
                          {isExpanded && (
                            <tr className="bg-[#FAF8F5]/30">
                              <td colSpan={7} className="px-3 py-3">
                                <div className="mb-1 text-[12px] text-[#72706B]">Doğru barkodu seçin:</div>
                                <div className="flex flex-wrap gap-2">
                                  {candidates.length > 0 ? candidates.map((c) => {
                                    const isSelected = selected === c.barcode;
                                    return (
                                      <button
                                        key={c.barcode}
                                        onClick={() => selectBarcode(line.line_number, c.barcode)}
                                        className={`flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[12px] transition-all ${
                                          isSelected
                                            ? "border-green-300 bg-green-100 text-green-800"
                                            : "border-[#92918B]/20 bg-white text-[#27251E] hover:border-[#27251E]"
                                        }`}
                                      >
                                        {isSelected && <Check className="h-3.5 w-3.5" />}
                                        <span className="font-mono">{c.barcode}</span>
                                        <span className="text-[10px] text-[#72706B]">{Math.round((c.score || 0) * 100)}%</span>
                                        {c.valid_checksum && <span className="text-[10px] text-green-600">✓</span>}
                                      </button>
                                    );
                                  }) : (
                                    <span className="text-[12px] text-[#92918B]">Aday bulunamadı.</span>
                                  )}
                                  {line.existing_barcode && (
                                    <button
                                      onClick={() => selectBarcode(line.line_number, line.existing_barcode || null)}
                                      className={`flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[12px] transition-all ${
                                        selected === line.existing_barcode
                                          ? "border-green-300 bg-green-100 text-green-800"
                                          : "border-blue-200 bg-blue-50 text-blue-700 hover:border-blue-400"
                                      }`}
                                    >
                                      {selected === line.existing_barcode && <Check className="h-3.5 w-3.5" />}
                                      <span className="font-mono">{line.existing_barcode}</span>
                                      <span className="text-[10px]">(faturadaki)</span>
                                    </button>
                                  )}
                                  <button
                                    onClick={() => selectBarcode(line.line_number, null)}
                                    className={`rounded-full border px-3 py-1.5 text-[12px] transition-all ${
                                      selected === null
                                        ? "border-red-300 bg-red-50 text-red-700"
                                        : "border-[#92918B]/20 bg-white text-[#92918B] hover:border-red-200"
                                    }`}
                                  >
                                    {selected === null && "✓ "}Barkod yok
                                  </button>
                                </div>
                                {candidates.length > 0 && (
                                  <div className="mt-2 text-[11px] text-[#92918B]">
                                    Kaynak: {candidates[0]?.source_title}
                                  </div>
                                )}
                              </td>
                            </tr>
                          )}
                        </>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              <div className="mt-4 flex items-center justify-between">
                <button
                  onClick={confirmInvoice}
                  disabled={invoiceConfirmStatus === "sending" || invoiceConfirmStatus === "sent"}
                  className={`flex items-center gap-2 rounded-md px-4 py-2 text-[14px] transition-colors ${
                    invoiceConfirmStatus === "sent"
                      ? "bg-green-100 text-green-700"
                      : invoiceConfirmStatus === "error"
                      ? "bg-red-100 text-red-700"
                      : "bg-[#27251E] text-white hover:bg-[#3a3832]"
                  } disabled:opacity-60`}
                >
                  {invoiceConfirmStatus === "sending" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                  {invoiceConfirmStatus === "sent" ? "Gönderildi" : invoiceConfirmStatus === "error" ? "Hata" : "Seçimleri Onayla ve Gönder"}
                </button>
                {invoiceConfirmMessage && (
                  <span className={`text-[12px] ${invoiceConfirmStatus === "error" ? "text-red-600" : "text-green-600"}`}>{invoiceConfirmMessage}</span>
                )}
              </div>
            </div>
          )}
          <div className="mt-8 grid grid-cols-[1fr_360px] gap-4">
            <div className="space-y-3">
              {activeTab === "search" && (
                results.length ? (
                  <>
                    <div className="flex items-center justify-end">
                      <button
                        onClick={() => { setResults([]); setRaw(null); setError(null); setProductName(""); }}
                        className="flex items-center gap-1 rounded-md border border-[#92918B]/20 px-2 py-1 text-[12px] text-[#72706B] hover:border-[#27251E] hover:text-[#27251E] transition-colors"
                      >
                        <X className="h-3 w-3" />Temizle
                      </button>
                    </div>
                    {results.map((r) => <Result key={r.mode} result={r} />)}
                  </>
                ) : (
                  <div className="flex min-h-[220px] items-center justify-center rounded-2xl border border-[#92918B]/20 text-[14px] text-[#72706B]">Henüz arama yapılmadı.</div>
                )
              )}
            </div>
            <div className="rounded-2xl border border-[#92918B]/20 p-3"><div className="mb-3 text-[14px] text-[#72706B]">Ham JSON</div><pre className="max-h-[620px] overflow-auto whitespace-pre-wrap rounded-lg bg-[#FAF8F5] p-3 text-[12px] leading-5">{raw ? JSON.stringify(raw, null, 2) : "{ }"}</pre></div>
          </div>
        </div>
      </section>
    </div>
  </main>;
}
