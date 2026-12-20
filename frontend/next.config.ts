import type { NextConfig } from "next";
import path from "node:path";

const nextConfig: NextConfig = {
  output: "standalone", // small self-contained server for the Docker image
  // Pin the tracing root so a stray lockfile in a parent folder is not picked up.
  outputFileTracingRoot: path.join(__dirname),
};

export default nextConfig;
