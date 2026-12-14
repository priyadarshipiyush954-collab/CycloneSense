import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

function lockDigest() {
  try {
    return createHash("sha256").update(readFileSync("package-lock.json")).digest("hex");
  } catch {
    return null;
  }
}
const digest = lockDigest();

export function release(runtimeProfile: string) {
  const sha = process.env.RELEASE_SHA ?? process.env.VERCEL_GIT_COMMIT_SHA ?? "";
  return {
    application: "CycloneSense", runtimeProfile, runtimeVersion: process.version,
    commitSha: /^[0-9a-f]{40}$/.test(sha) ? sha : null,
    dependencyLockSha256: digest,
  };
}
