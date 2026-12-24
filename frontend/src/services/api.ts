export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

/**
 * Helper HTTP untuk browser: otomatis menyertakan cookie HttpOnly (credentials: include)
 * serta memformat pesan error dari FastAPI/Pydantic menjadi bahasa yang mudah dibaca.
 */
export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const url = path.startsWith("http") ? path : `${API_BASE_URL}${path}`;
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(url, {
      ...options,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiError("Tidak dapat terhubung ke server backend.", 0);
  }

  if (!response.ok) {
    let message = `Permintaan gagal (HTTP ${response.status}).`;
    try {
      const data = (await response.json()) as {
        detail?: string;
        errors?: Array<{ field: string; message: string }>;
      };
      if (data.errors && data.errors.length > 0) {
        const first = data.errors[0];
        message = `${data.detail || "Validasi gagal"} (${first.field}: ${first.message})`;
      } else if (typeof data.detail === "string") {
        message = data.detail;
      }
    } catch {
      // Abaikan jika respons bukan JSON
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

/** Mengunduh file CSV terautentikasi dari backend. */
export async function downloadAuthenticatedCsv(
  path: string,
  filename: string
): Promise<void> {
  const url = `${API_BASE_URL}${path}`;
  const response = await fetch(url, { credentials: "include" });
  if (!response.ok) {
    throw new ApiError("Gagal mengunduh berkas CSV.", response.status);
  }
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = objectUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(objectUrl);
}
