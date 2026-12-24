"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { PublicNavbar } from "@/components/PublicNavbar";
import { SourceBadge, StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ApiError } from "@/services/api";
import {
  formatDateTime,
  formatRupiah,
  ORDER_STATUS_FLOW,
  ORDER_STATUS_LABELS,
} from "@/services/format";
import type { PublicTrackData, Review } from "@/services/types";

function TrackContent() {
  const params = useSearchParams();
  const initialToken = params.get("token") || "";

  const [tokenInput, setTokenInput] = useState(initialToken);
  const [activeToken, setActiveToken] = useState(initialToken);
  const [data, setData] = useState<PublicTrackData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Form ulasan
  const [rating, setRating] = useState(5);
  const [reviewerName, setReviewerName] = useState("");
  const [comment, setComment] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [reviewError, setReviewError] = useState("");
  const [reviewSuccess, setReviewSuccess] = useState("");

  const fetchOrder = useCallback(async (token: string) => {
    if (!token.trim()) return;
    setLoading(true);
    setError("");
    setReviewError("");
    setReviewSuccess("");
    try {
      const result = await apiFetch<PublicTrackData>(
        `/api/public/track/${encodeURIComponent(token.trim())}`
      );
      setData(result);
      setActiveToken(token.trim());
      setReviewerName(result.customer_name);
    } catch (err) {
      setData(null);
      setError(
        err instanceof ApiError
          ? err.message
          : "Pesanan tidak ditemukan."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (initialToken) {
      fetchOrder(initialToken);
    }
  }, [initialToken, fetchOrder]);

  async function handleSearch(event: React.FormEvent) {
    event.preventDefault();
    await fetchOrder(tokenInput);
  }

  async function handleReviewSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!activeToken) return;
    setSubmitting(true);
    setReviewError("");
    setReviewSuccess("");
    try {
      const review = await apiFetch<Review>(
        `/api/public/orders/${encodeURIComponent(activeToken)}/review`,
        {
          method: "POST",
          body: JSON.stringify({
            rating,
            comment: comment.trim(),
            reviewer_name: reviewerName.trim() || "Pelanggan",
          }),
        }
      );
      setData((prev) => (prev ? { ...prev, review } : prev));
      setReviewSuccess("Terima kasih! Ulasan Anda berhasil disimpan dan dievaluasi.");
      setComment("");
    } catch (err) {
      setReviewError(
        err instanceof ApiError ? err.message : "Gagal mengirim ulasan."
      );
    } finally {
      setSubmitting(false);
    }
  }

  const currentIdx = data ? ORDER_STATUS_FLOW.indexOf(data.status) : -1;

  return (
    <main className="mx-auto max-w-4xl px-4 py-10">
      <div className="card p-6">
        <h1 className="text-2xl font-bold text-slate-900">
          Lacak Status Cucian &amp; Ulasan
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Masukkan token pelacakan UUID yang tertera pada nota pesanan Anda.
        </p>
        <form onSubmit={handleSearch} className="mt-4 flex flex-col gap-3 sm:flex-row">
          <input
            type="text"
            value={tokenInput}
            onChange={(e) => setTokenInput(e.target.value)}
            placeholder="Token UUID pesanan..."
            className="input-field font-mono text-xs"
            required
          />
          <button type="submit" disabled={loading} className="btn-primary shrink-0 px-6">
            {loading ? "Mencari..." : "Cek Status"}
          </button>
        </form>
        {error && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {error}
          </div>
        )}
      </div>

      {data && (
        <div className="mt-6 space-y-6">
          <section className="card p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="text-xs font-semibold uppercase text-slate-500">
                  Kode Pesanan
                </p>
                <h2 className="text-xl font-bold text-slate-900">{data.order_code}</h2>
                <p className="mt-1 text-sm text-slate-600">
                  Pelanggan: <span className="font-semibold">{data.customer_name}</span>
                </p>
              </div>
              <div className="text-right">
                <StatusBadge status={data.status} />
                <p className="mt-2 text-lg font-bold text-slate-900">
                  {formatRupiah(data.total_price)}
                </p>
                <p className="text-xs font-semibold text-slate-600">
                  {data.is_paid ? "Lunas" : "Belum Lunas"}
                </p>
              </div>
            </div>

            {data.status !== "DIBATALKAN" && (
              <div className="mt-6 grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-6">
                {ORDER_STATUS_FLOW.map((step, idx) => {
                  const done = idx <= currentIdx;
                  return (
                    <div
                      key={step}
                      className={`rounded-xl border p-2.5 text-center text-xs font-semibold ${
                        done
                          ? "border-teal-300 bg-teal-50 text-teal-800"
                          : "border-slate-200 bg-slate-50 text-slate-400"
                      }`}
                    >
                      {ORDER_STATUS_LABELS[step]}
                    </div>
                  );
                })}
              </div>
            )}

            <div className="mt-6 border-t border-slate-100 pt-4">
              <h3 className="text-sm font-bold text-slate-900">Detail Layanan</h3>
              <ul className="mt-2 space-y-1 text-sm text-slate-700">
                {data.items.map((item) => (
                  <li key={item.id} className="flex justify-between">
                    <span>
                      {item.service_name} ({item.weight_kg} kg × {formatRupiah(item.unit_price)})
                    </span>
                    <span className="font-semibold">{formatRupiah(item.subtotal)}</span>
                  </li>
                ))}
              </ul>
              {data.notes && (
                <p className="mt-2 text-xs text-slate-500">Catatan: {data.notes}</p>
              )}
            </div>
          </section>

          <section className="card p-6">
            <h3 className="text-base font-bold text-slate-900">Riwayat Perubahan Status</h3>
            <ol className="mt-3 space-y-3">
              {data.status_history.map((item) => (
                <li
                  key={item.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50 px-4 py-2.5 text-sm"
                >
                  <div>
                    <span className="font-semibold text-slate-900">
                      {ORDER_STATUS_LABELS[item.to_status] || item.to_status}
                    </span>
                    {item.note && <span className="ml-2 text-slate-600">— {item.note}</span>}
                  </div>
                  <span className="text-xs text-slate-500">
                    {formatDateTime(item.changed_at)}
                  </span>
                </li>
              ))}
            </ol>
          </section>

          <section className="card p-6">
            <h3 className="text-base font-bold text-slate-900">
              Ulasan Pelanggan &amp; Evaluasi AI
            </h3>

            {data.review ? (
              <div className="mt-3 space-y-3">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                  <p className="text-sm font-semibold text-slate-900">
                    {data.review.reviewer_name} • Rating {data.review.rating}/5
                  </p>
                  <p className="mt-1 text-sm text-slate-700">{data.review.comment}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {formatDateTime(data.review.created_at)}
                  </p>
                </div>

                {data.review.evaluation && (
                  <div className="rounded-xl border border-teal-200 bg-teal-50/70 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm font-bold text-teal-900">
                        Evaluasi Otomatis ({data.review.evaluation.evaluator_name})
                      </p>
                      <SourceBadge source={data.review.evaluation.source} />
                    </div>
                    <div className="mt-2 grid gap-2 text-sm sm:grid-cols-3">
                      <div>
                        <span className="text-xs text-slate-600">Grade</span>
                        <p className="text-xl font-extrabold text-teal-800">
                          {data.review.evaluation.grade}
                        </p>
                      </div>
                      <div>
                        <span className="text-xs text-slate-600">Skor Kemiripan</span>
                        <p className="text-xl font-bold text-slate-900">
                          {(data.review.evaluation.similarity_score * 100).toFixed(0)}%
                        </p>
                      </div>
                      <div>
                        <span className="text-xs text-slate-600">Percobaan</span>
                        <p className="text-xl font-bold text-slate-900">
                          {data.review.evaluation.attempts}×
                        </p>
                      </div>
                    </div>
                    <p className="mt-2 text-sm text-slate-700">
                      {data.review.evaluation.notes}
                    </p>
                  </div>
                )}
              </div>
            ) : data.status === "SELESAI" ? (
              <form onSubmit={handleReviewSubmit} className="mt-3 space-y-3">
                {reviewError && (
                  <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
                    {reviewError}
                  </div>
                )}
                {reviewSuccess && (
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
                    {reviewSuccess}
                  </div>
                )}
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="label-text">Nama Anda</label>
                    <input
                      type="text"
                      className="input-field"
                      value={reviewerName}
                      onChange={(e) => setReviewerName(e.target.value)}
                      required
                      minLength={2}
                    />
                  </div>
                  <div>
                    <label className="label-text">Rating (1–5)</label>
                    <select
                      className="input-field"
                      value={rating}
                      onChange={(e) => setRating(Number(e.target.value))}
                    >
                      {[5, 4, 3, 2, 1].map((n) => (
                        <option key={n} value={n}>
                          {n} Bintang
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
                <div>
                  <label className="label-text">Komentar Ulasan</label>
                  <textarea
                    rows={3}
                    className="input-field"
                    value={comment}
                    onChange={(e) => setComment(e.target.value)}
                    placeholder="Ceritakan pengalaman Anda (mis. bersih, wangi, rapi, cepat, ramah)..."
                    required
                    minLength={3}
                    maxLength={500}
                  />
                </div>
                <button type="submit" disabled={submitting} className="btn-primary">
                  {submitting ? "Mengirim & Mengevaluasi..." : "Kirim Ulasan"}
                </button>
              </form>
            ) : (
              <p className="mt-2 text-sm text-slate-600">
                Ulasan dapat diberikan setelah pesanan selesai diproses.
              </p>
            )}
          </section>
        </div>
      )}
    </main>
  );
}

export default function TrackPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <PublicNavbar />
      <Suspense fallback={<div className="p-8 text-center text-sm">Memuat halaman pelacakan...</div>}>
        <TrackContent />
      </Suspense>
    </div>
  );
}
