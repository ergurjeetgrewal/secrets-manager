export type Envelope<T> = {
  status: number;
  message: string;
  data: T;
};

export class ApiError extends Error {
  readonly status: number;
  readonly data: unknown;

  constructor(status: number, message: string, data: unknown = null) {
    super(`${status}: ${message}`);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

export type ClientOptions = {
  baseUrl: string;
  token: string;
  fetch?: typeof fetch;
};

function paramPath(name: string): string {
  return name.startsWith("/") ? name : `/${name}`;
}

export class Client {
  private readonly baseUrl: string;
  private readonly token: string;
  private readonly fetchImpl: typeof fetch;

  readonly secrets: SecretsAPI;
  readonly parameters: ParametersAPI;
  readonly firms: FirmsAPI;

  constructor(opts: ClientOptions) {
    this.baseUrl = opts.baseUrl.replace(/\/$/, "");
    this.token = opts.token;
    this.fetchImpl = opts.fetch ?? fetch;
    this.secrets = new SecretsAPI(this);
    this.parameters = new ParametersAPI(this);
    this.firms = new FirmsAPI(this);
  }

  async request<T>(method: string, path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    headers.set("Authorization", `Bearer ${this.token}`);
    headers.set("Accept", "application/json");
    if (init.body && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    const res = await this.fetchImpl(`${this.baseUrl}${path}`, { ...init, method, headers });
    let body: Envelope<T>;
    try {
      body = (await res.json()) as Envelope<T>;
    } catch {
      throw new ApiError(res.status, (await res.text()) || "Non-JSON response");
    }
    if (typeof body?.status !== "number") {
      throw new ApiError(res.status, "Response missing Prosbro envelope", body);
    }
    if (body.status >= 400 || res.status >= 400) {
      throw new ApiError(body.status, body.message || res.statusText, body.data);
    }
    return body.data;
  }

  health(): Promise<Record<string, unknown>> {
    return this.request("GET", "/health");
  }

  ready(): Promise<Record<string, unknown>> {
    return this.request("GET", "/health/ready");
  }
}

class FirmsAPI {
  constructor(private readonly c: Client) {}

  me(): Promise<Record<string, unknown>> {
    return this.c.request("GET", "/api/v1/firms/me");
  }
}

class SecretsAPI {
  constructor(private readonly c: Client) {}

  create(name: string, secretString: string, description?: string) {
    return this.c.request<Record<string, unknown>>("POST", "/api/v1/secrets", {
      body: JSON.stringify({
        name,
        secret_string: secretString,
        description: description ?? null,
      }),
    });
  }

  describe(name: string) {
    return this.c.request<Record<string, unknown>>("GET", `/api/v1/secrets/${name}`);
  }

  async get(name: string, opts: { stage?: string; version?: number } = {}): Promise<string> {
    const q = new URLSearchParams({ with_value: "true" });
    if (opts.stage) q.set("stage", opts.stage);
    if (opts.version != null) q.set("version", String(opts.version));
    const data = await this.c.request<{ secret_string: string }>(
      "GET",
      `/api/v1/secrets/${name}?${q}`,
    );
    return data.secret_string;
  }

  put(name: string, secretString: string, promoteToCurrent = true) {
    return this.c.request<Record<string, unknown>>("PUT", `/api/v1/secrets/${name}`, {
      body: JSON.stringify({
        secret_string: secretString,
        promote_to_current: promoteToCurrent,
      }),
    });
  }

  list() {
    return this.c.request<Record<string, unknown>[]>("GET", "/api/v1/secrets");
  }

  delete(name: string) {
    return this.c.request<null>("DELETE", `/api/v1/secrets/${name}`);
  }
}

class ParametersAPI {
  constructor(private readonly c: Client) {}

  put(
    name: string,
    value: string,
    opts: { type?: string; overwrite?: boolean; description?: string } = {},
  ) {
    return this.c.request<Record<string, unknown>>("PUT", "/api/v1/parameters", {
      body: JSON.stringify({
        name: paramPath(name),
        value,
        type: opts.type ?? "STRING",
        overwrite: opts.overwrite ?? false,
        description: opts.description ?? null,
      }),
    });
  }

  async get(name: string, opts: { decrypt?: boolean } = {}): Promise<string | null> {
    const path = paramPath(name);
    const q = new URLSearchParams({
      with_decryption: opts.decrypt ? "true" : "false",
    });
    const data = await this.c.request<{ value: string | null }>(
      "GET",
      `/api/v1/parameters${path}?${q}`,
    );
    return data.value ?? null;
  }

  list(path?: string, recursive = true) {
    const q = new URLSearchParams({ recursive: String(recursive) });
    if (path) q.set("path", path);
    return this.c.request<Record<string, unknown>[]>("GET", `/api/v1/parameters?${q}`);
  }

  delete(name: string) {
    return this.c.request<null>("DELETE", `/api/v1/parameters${paramPath(name)}`);
  }
}
