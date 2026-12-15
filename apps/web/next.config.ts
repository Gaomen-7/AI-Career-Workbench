import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Dev-only: allow loopback alias so HMR works when opening via 127.0.0.1.
  allowedDevOrigins: ["127.0.0.1"],
};

export default nextConfig;