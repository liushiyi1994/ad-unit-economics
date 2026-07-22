import type { NextConfig } from "next";

const isGitHubPagesBuild = process.env.GITHUB_PAGES === "true";

const nextConfig: NextConfig = isGitHubPagesBuild
  ? {
      output: "export",
      basePath: "/newsbreak-ad-unit-economics",
      trailingSlash: true,
      typescript: {
        tsconfigPath: "tsconfig.pages.json",
      },
      images: {
        unoptimized: true,
      },
    }
  : {};

export default nextConfig;
