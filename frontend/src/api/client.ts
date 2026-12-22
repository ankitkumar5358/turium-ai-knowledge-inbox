
const BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ??
  "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function getErrorMessage(payload: unknown): string {
  if (
    typeof payload === "object" &&
    payload !== null &&
    "detail" in payload
  ) {
    const detail = payload.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (Array.isArray(detail)) {
      const messages = detail
        .map((item: unknown) => {
          if (
            typeof item === "object" &&
            item !== null &&
            "msg" in item
          ) {
            return String(item.msg);
          }

          return "";
        })
        .filter(Boolean);

      if (messages.length > 0) {
        return messages.join(". ");
      }
    }
  }

  return "Something went wrong. Please try again.";
}

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
  acceptedStatuses: number[] = [],
): Promise<T> {
  const headers = new Headers(options.headers);

  headers.set("Accept", "application/json");

  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(
    `${BASE_URL}${endpoint}`,
    {
      ...options,
      headers,
    },
  );

  const payload: unknown = await response
    .json()
    .catch(() => null);

  if (
    !response.ok &&
    !acceptedStatuses.includes(response.status)
  ) {
    throw new ApiError(
      getErrorMessage(payload),
      response.status,
    );
  }

  return payload as T;
}
