import type { NextConfig } from "next";

const backendInternal = process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Proxy opsional agar cookie HttpOnly tetap same-origin saat deploy di domain terpisah
  async rewrites() {
    return [
      {
        source: "/backend-api/api/:path*",,
        destination: `${backendInternal}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
