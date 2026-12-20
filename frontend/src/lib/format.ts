export function titleCase(value: string): string { return value.replace(/[_-]/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase()); }
export function formatDate(value?: string): string { if (!value) return "Not recorded"; const date = new Date(value); return Number.isNaN(date.valueOf()) ? value : date.toLocaleString(); }
export function formatBytes(value: number): string { return value < 1024 ? `${value} B` : `${(value / 1024).toFixed(1)} KB`; }
export function profileName(value: unknown): string { if (typeof value === "string") return value; if (value && typeof value === "object" && "name" in value && typeof value.name === "string") return value.name; return "Unknown profile"; }
export function asText(value: unknown): string { return typeof value === "string" ? value : JSON.stringify(value, null, 2); }
