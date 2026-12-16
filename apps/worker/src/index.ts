/**
 * FastAPI のコンテナの前に置く Worker。
 *
 * - 受けたリクエストは、すべてコンテナの FastAPI にそのまま渡す
 * - コンテナは、名前を固定した1つの Durable Object（Api）が起動・停止する。なので、コンテナは1台だけになる
 * - FastAPI の環境変数は Worker のシークレットに入れておき、コンテナの起動時に渡す
 * - 10分使われないとコンテナは止まり、次のリクエストで起動し直す（デモの前に /health を呼んで起こす）
 */
import { DurableObject } from "cloudflare:workers";

const PORT = 8000;
// 1/2 vCPU・4GiB。SigLIP 2 を同じコンテナで動かすため（docs/spec.md の「デプロイ先」）
const INSTANCE = "standard-1";
const INACTIVITY_TIMEOUT_MS = 10 * 60 * 1000;
// 起動を待つ上限。SigLIP 2 の読み込みも待てるように長めにとる
const STARTUP_TIMEOUT_MS = 2 * 60 * 1000;

// FastAPI に渡す環境変数（docs/architecture.md の「環境変数（FastAPI）」）
const API_ENV_NAMES = [
  "SUPABASE_URL",
  "SUPABASE_JWKS_URL",
  "DATABASE_URL",
  "SUPABASE_SERVICE_ROLE_KEY",
  "SAKURA_AI_API_KEY",
  "YAHOO_CLIENT_ID",
  "INTERNAL_JOB_TOKEN",
] as const;

type ApiEnvName = (typeof API_ENV_NAMES)[number];
type Secrets = Partial<Record<ApiEnvName, string>>;

export class Api extends DurableObject<Env> {
  private starting: Promise<void> | undefined;

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    // Durable Object だけが作り直されたときは、動いているコンテナの停止のタイマーを付け直す
    const container = ctx.container;
    if (container?.running) {
      void ctx.blockConcurrencyWhile(() => container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS));
    }
  }

  async fetch(request: Request): Promise<Response> {
    const container = this.ctx.container!;
    // 毎回 /health を確かめる。固まったコンテナに渡し続けないように、温まったあとも省かない
    // 同時に来たリクエストは、1回の確認（と起動）を一緒に待つ
    this.starting ??= this.startAndWaitForPort().finally(() => {
      this.starting = undefined;
    });
    try {
      await this.starting;
    } catch (error) {
      console.error(error);
      return Response.json(
        { detail: "API を起動できなかった。しばらくしてからやり直す" },
        { status: 503, headers: { "retry-after": "10" } },
      );
    }

    // コンテナへは http で渡す。ホストは書き換えない（FastAPI がリダイレクト先などの URL を作るときに使うため）
    const url = new URL(request.url);
    url.protocol = "http:";
    const forwarded = new Request(url, request);
    // FastAPI は X-Forwarded-* を信用する（apps/backend/Dockerfile）。クライアントが付けた値で偽れないように、ここで上書きする
    forwarded.headers.set("x-forwarded-proto", new URL(request.url).protocol.replace(":", ""));
    forwarded.headers.delete("x-forwarded-for");
    const clientIp = request.headers.get("cf-connecting-ip");
    if (clientIp) {
      forwarded.headers.set("x-forwarded-for", clientIp);
    }
    return container.getTcpPort(PORT).fetch(forwarded);
  }

  private async startAndWaitForPort(): Promise<void> {
    const container = this.ctx.container!;
    if (!container.running) {
      container.start({
        image: container.images.base,
        instance: INSTANCE,
        // Supabase や AI Engine を呼ぶので、外に出られるようにする
        enableInternet: true,
        env: apiEnv(this.env),
      });
    }
    await container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS);

    // running は起動を頼んだというだけなので、FastAPI の /health が返るまで待つ
    const port = container.getTcpPort(PORT);
    const deadline = Date.now() + STARTUP_TIMEOUT_MS;
    while (Date.now() < deadline) {
      if (!container.running) {
        throw new Error("コンテナが起動の途中で止まった");
      }
      try {
        const response = await port.fetch("http://container/health", {
          signal: AbortSignal.timeout(1000),
        });
        await response.body?.cancel();
        if (response.ok) {
          return;
        }
      } catch {
        // まだポートが開いていない
      }
      await scheduler.wait(200);
    }
    // 応答しないコンテナは止めて、次のリクエストで起動し直せるようにする
    const error = new Error(`コンテナの FastAPI が ${STARTUP_TIMEOUT_MS / 1000} 秒以内に起動しなかった`);
    await container.destroy(error);
    throw error;
  }
}

/** シークレットから FastAPI の環境変数を作る。まだ登録していない・空のものは渡さない。 */
function apiEnv(env: Env): Record<string, string> {
  const secrets: Secrets = env;
  return Object.fromEntries(
    API_ENV_NAMES.flatMap((name) => {
      const value = secrets[name];
      return value ? [[name, value]] : [];
    }),
  );
}

export default {
  async fetch(request, env): Promise<Response> {
    return env.API.getByName("api").fetch(request);
  },
} satisfies ExportedHandler<Env>;
