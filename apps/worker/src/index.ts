/**
 * FastAPI のコンテナの前に置く Worker。
 *
 * - 受けたリクエストは、すべてコンテナの FastAPI にそのまま渡す
 * - FastAPI の環境変数は Worker のシークレットに入れておき、コンテナの起動時に渡す
 * - コンテナはしばらく使われないとスリープし、次のリクエストで起動し直す（デモの前に /health を呼んで起こす）
 */
import { Container, getContainer } from "@cloudflare/containers";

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

export class Api extends Container<Env> {
  defaultPort = 8000;
  sleepAfter = "10m";
  // 起動を待つときに叩く場所。FastAPI の /health
  pingEndpoint = "container/health";

  constructor(ctx: DurableObjectState<Env>, env: Env) {
    super(ctx, env);
    // まだ登録していない・空のシークレットは渡さない
    const secrets: Secrets = env;
    this.envVars = Object.fromEntries(
      API_ENV_NAMES.flatMap((name) => {
        const value = secrets[name];
        return value ? [[name, value]] : [];
      }),
    );
  }
}

export default {
  async fetch(request, env): Promise<Response> {
    return getContainer(env.API).fetch(request);
  },
} satisfies ExportedHandler<Env>;
