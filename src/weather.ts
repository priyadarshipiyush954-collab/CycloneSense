// Current conditions + 48 h surface-pressure series for a point, from Open-Meteo (keyless, CC BY 4.0).
import { record } from "../shared/record";
import { provenance, utcStamp, type Provenance } from "../shared/provenance";
export interface Weather {
  provenance: Provenance;
  time: string;
  temp: number;
  humidity: number;
  pressure: number;
  windKmh: number;
  windDir: number;
  gustKmh: number;
  series: number[]; // hourly pressure, hPa: 24 h back to 24 h ahead
  nowIndex: number; // position of "now" in series
  tendency3h: number | null; // hPa change over the last 3 h
}

const num = (x: unknown, what: string) => {
  if (typeof x !== "number" || !Number.isFinite(x)) throw new Error(`weather data missing ${what}`);
  return x;
};

export function parseWeather(j: unknown, retrievedAt: string | null = null): Weather {
  const c = record(record(j).current);
  const h = record(record(j).hourly);
  const humidity = num(c.relative_humidity_2m, "humidity");
  const direction = num(c.wind_direction_10m, "wind direction");
  const pressure = num(c.surface_pressure, "pressure");
  const windKmh = num(c.wind_speed_10m, "wind");
  const gustKmh = num(c.wind_gusts_10m, "gusts");
  if (!c || !Array.isArray(h?.time) || !Array.isArray(h?.surface_pressure)) throw new Error("unexpected weather response");
  const hour = String(c.time).slice(0, 13) + ":00";
  const idx = h.time.indexOf(hour);
  const time = utcStamp(c.time);
  if (!time || idx < 0 || h.time.length !== h.surface_pressure.length || humidity < 0
    || humidity > 100 || direction < 0 || direction > 360
    || pressure <= 0 || windKmh < 0 || gustKmh < 0)
    throw new Error("Invalid weather data");
  const series: number[] = h.surface_pressure.map((p: unknown) => (typeof p === "number" ? p : NaN));
  const nowIndex = idx >= 0 ? idx : Math.min(24, series.length - 1);
  const back = series[nowIndex - 3], now = series[nowIndex];
  return {
    time,
    provenance: provenance("provider_reported", "Open-Meteo", "forecast", "Modelled point weather",
      ["Surface pressure at the requested location."], { validAt: time, retrievedAt, units: { wind: "km/h", pressure: "hPa", temperature: "degC", humidity: "%", direction: "degrees" } }),
    temp: num(c.temperature_2m, "temperature"),
    humidity, pressure, windKmh, windDir: direction, gustKmh,
    series,
    nowIndex,
    tendency3h: Number.isFinite(back) && Number.isFinite(now) ? now - back : null,
  };
}

export async function fetchWeather(lat: number, lon: number, signal?: AbortSignal): Promise<Weather> {
  if(import.meta.env?.VITE_PRIVATE_DEMO)throw new Error('Weather disabled in synthetic demo');
  const url = "https://api.open-meteo.com/v1/forecast?latitude=" + lat + "&longitude=" + lon +
    "&current=temperature_2m,relative_humidity_2m,surface_pressure,wind_speed_10m,wind_direction_10m,wind_gusts_10m" +
    "&hourly=surface_pressure&past_hours=24&forecast_hours=24&timezone=UTC";
  const r = await fetch(url, { signal });
  if (!r.ok) throw new Error(`weather service responded ${r.status}`);
  return parseWeather(await r.json(), new Date().toISOString());
}
