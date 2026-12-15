/** Inspect JSON members without trusting the upstream schema. */
export function record(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? value as Record<string, unknown> : {};
}

export function featuresOf(value: unknown) {
  const features = record(value).features;
  return Array.isArray(features) ? features.map((item: unknown) => {
    const f = record(item);
    return { type: f.type, properties: record(f.properties), geometry: record(f.geometry) };
  }) : [];
}
