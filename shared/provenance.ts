export const sourceClasses = ["official_advisory", "provider_reported", "observation", "historical_best_track",
  "experimental_prediction", "heuristic_estimate", "synthetic_example", "unavailable", "unknown"] as const;
export type SourceClass = typeof sourceClasses[number];

export interface Provenance {
  sourceClass: SourceClass;
  provider: string | null;
  product: string | null;
  method: string | null;
  issuer?: string | null;
  sourceRef?: string | null;
  recordId?: string | null;
  revision?: string | null;
  observedAt?: string | null;
  acquiredAt?: string | null;
  issuedAt?: string | null;
  validAt?: string | null;
  retrievedAt?: string | null;
  generatedAt?: string | null;
  model?: string | null;
  modelVersion?: string | null;
  units?: Record<string, string>;
  limitations: string[];
  validationStatus: "unverified";
  operationalEligibility: "not_approved";
}

export function provenance(sourceClass: SourceClass, provider: string | null, product: string | null,
  method: string | null, limitations: string[], details: Partial<Omit<Provenance, "sourceClass" | "provider" | "product" | "method" | "limitations" | "validationStatus" | "operationalEligibility">> = {}): Provenance {
  if (!sourceClasses.includes(sourceClass)) throw new Error("Unknown source classification");
  if (sourceClass === "official_advisory" && !(details.issuer && product && details.sourceRef))
    throw new Error("An official advisory requires issuer, product and source evidence");
  return { ...details, sourceClass, provider, product, method, limitations, validationStatus: "unverified", operationalEligibility: "not_approved" };
}

/** GDACS and the UTC Open-Meteo request use UTC for zone-less timestamps. */
export function utcStamp(value: unknown): string | null {
  if (typeof value !== "string") return null;
  const match = /^(\d{4}-\d\d-\d\d)T\d\d:\d\d(?::\d\d(?:\.\d+)?)?(Z|[+-]\d\d:\d\d)?$/i.exec(value);
  if (!match) return null;
  const day = new Date(match[1] + "T00:00:00Z");
  if (!Number.isFinite(+day) || day.toISOString().slice(0, 10) !== match[1] || Number(value.slice(11, 13)) > 23) return null;
  const ms = Date.parse(match[2] ? value : value + "Z");
  return Number.isFinite(ms) ? new Date(ms).toISOString() : null;
}

export function providerWind(raw: unknown, unit: unknown) {
  const number = typeof raw === "number" || (typeof raw === "string" && raw.trim() !== "") ? Number(raw) : NaN;
  const originalValue = Number.isFinite(number) && number >= 0 ? number : null;
  const originalUnit = typeof unit === "string" ? unit.trim() : null;
  const conversion = /^(kn|kt|kts|knots?)$/i.test(originalUnit ?? "") ? "identity"
    : /^(km\/h|kmh|kph)$/i.test(originalUnit ?? "") ? "km/h divided by 1.852"
    : originalUnit === "m/s" ? "m/s multiplied by 3600/1852" : null;
  const kt = originalValue === null || conversion === null ? null : conversion === "identity" ? originalValue
    : originalUnit === "m/s" ? originalValue * 3600 / 1852 : originalValue / 1.852;
  return { originalValue, originalUnit, canonicalUnit: "kt", kt, conversion, averagingPeriod: null };
}
