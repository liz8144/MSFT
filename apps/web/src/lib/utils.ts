import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) { return twMerge(clsx(inputs)); }

// Display formatting only. All financial calculations come from FastAPI.
export function money(value: number | null) {
  return value === null ? "Unavailable" : new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(value);
}
export function percent(value: number | null, signed = false) {
  return value === null ? "Unavailable" : `${signed && value > 0 ? "+" : ""}${value.toFixed(1)}%`;
}

export function metricFormat(value: number | null, unit: string) {
  if (value === null) return "Unavailable";
  if (unit === "percent") return percent(value);
  if (unit === "multiple") return `${value.toFixed(2)}×`;
  if (unit === "percentage_points") return `${value.toFixed(2)} pp`;
  return money(value);
}
