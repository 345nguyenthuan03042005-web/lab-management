import axios from "axios";

type ApiErrorPayload = { detail?: unknown; error?: unknown; message?: unknown };

function firstMessage(value: unknown): string | null {
  if (typeof value === "string") {
    return /^\s*<(?:!doctype\b|html\b|head\b|body\b)/i.test(value) ? null : value;
  }
  if (Array.isArray(value)) return value.map(firstMessage).filter(Boolean).join(" ");
  if (value && typeof value === "object") {
    const payload = value as ApiErrorPayload;
    return firstMessage(payload.detail ?? payload.message ?? payload.error)
      ?? Object.values(value).map(firstMessage).find(Boolean)
      ?? null;
  }
  return null;
}

export function getApiErrorMessage(error: unknown, fallback = "Đã xảy ra lỗi. Vui lòng thử lại."): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) return "Không thể kết nối máy chủ. Kiểm tra kết nối mạng và thử lại.";
    const contentType = error.response.headers?.["content-type"];
    if (typeof contentType === "string" && contentType.toLowerCase().includes("text/html")) return fallback;
    const message = firstMessage(error.response.data);
    if (message) return message;
  }
  return fallback;
}
