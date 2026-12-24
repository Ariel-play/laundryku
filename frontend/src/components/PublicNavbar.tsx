import Link from "next/link";

export function PublicNavbar() {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <Link href="/" className="flex items-center gap-2 font-bold text-slate-900">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-sm text-white">
            LK
          </span>
          <span className="text-lg tracking-tight">LaundryKu</span>
        </Link>
        <nav className="flex flex-wrap items-center gap-4 text-sm font-medium text-slate-600">
          <Link href="/track" className="hover:text-teal-700">
            Lacak Cucian
          </Link>
          <Link href="/csr" className="hover:text-teal-700">
            Layanan (CSR)
          </Link>
          <Link href="/ssr" className="hover:text-teal-700">
            Layanan (SSR)
          </Link>
          <Link href="/monitoring" className="hover:text-teal-700">
            Monitoring
          </Link>
          <Link href="/login" className="btn-primary py-1.5">
            Masuk Staf
          </Link>
        </nav>
      </div>
    </header>
  );
}
