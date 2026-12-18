# OCI へのデプロイ手順

対象：本番の API（FastAPI＋SigLIP 2）を、OCI（Oracle Cloud）の Always Free の VM に置く人

## TL;DR

- VM は東京リージョンの `VM.Standard.A1.Flex`（ARM64）で、Ubuntu 24.04 を使う。まず 1 OCPU・4 GB で作る
- 7日間 CPU・ネットワーク・メモリがすべて20%未満だと、アイドルとして回収されることがある。この API はメモリをあまり使わないので、メモリの使用率を見張る
- 外に開けるのは 80 番と 443 番だけで、OCI のセキュリティリストと VM の中の iptables の両方で開ける
- `deploy/` で `docker compose up -d --build` すると、FastAPI と Caddy が起動する。Caddy が Let's Encrypt から証明書を取る
- 在庫切れ通知は、systemd timer が毎日1回、内部 API を呼ぶ
- シークレットは VM の `deploy/.env` にだけ置き、コミットしない

## 構成

```text
アプリ ──HTTPS──▶ Caddy（80・443）──▶ api コンテナ（FastAPI＋SigLIP 2、8000）──▶ Supabase・AI Engine など
                                        ▲
              systemd timer（毎日1回）──┘ 127.0.0.1:8000
```

- 使うファイルは `deploy/` にまとめている
  - `compose.yaml`：api（`apps/backend/Dockerfile`）と Caddy
  - `Caddyfile`：`API_DOMAIN` を HTTPS で受けて api に渡す
  - `.env.example`：`deploy/.env` のひな形
  - `stock-alerts.sh` と `systemd/`：在庫切れ通知の定期実行
- api の 8000 番は、Caddy とホストの `127.0.0.1` にしか出さない
- イメージは VM の上でビルドする。レジストリは使わない
- SigLIP 2 のモデルはビルドのときにイメージに入れる。起動時にはダウンロードしない

構成を選んだ理由は、`spec.md` の「技術構成・開発方針」と `architecture.md` の「デプロイ」にある。

## アカウントと VM を作るとき

- アカウントを作るとき、ホームリージョンは **Japan East (Tokyo)** を選ぶ
  - 無料の VM はホームリージョンにしか作れず、ホームリージョンは後から変えられない
  - 本人確認のためにクレジットカードが要る
- VM（Compute → Instances → Create instance）は次の設定で作る
  - Image：Canonical Ubuntu 24.04（Minimal でないもの）。Shape に A1.Flex を選ぶと aarch64 の版になる
  - Shape：Ampere の `VM.Standard.A1.Flex`、1 OCPU・メモリ 4 GB
  - Security：Shielded instance は有効にしない。有効にすると、起動後は名前しか変えられず、メモリを減らせなくなる
  - Networking：新しい VCN とパブリックサブネットを作り、パブリック IPv4 を割り当てる
    - 新しい VCN を作る画面ではパブリック IPv4 を選べないことがある。そのときは作成後に、Primary VNIC → IP administration → Edit で Ephemeral public IP を付ける
  - SSH キー：自分の公開鍵を登録する。ログインするユーザーは `ubuntu`
  - Boot volume：初期値（50 GB）のまま
- 「Out of host capacity」で作れないときは、時間を置いてやり直す
  - それでも作れないときは、アカウントを Pay As You Go（PAYG）にアップグレードする。無料枠の中なら料金はかからない
    - 2026年12月に作ったときは、無料のアカウントでは在庫切れで作れず、PAYG にしたら作れた
    - 作成に失敗しても VCN だけ先にできていることがある。やり直すときは、その VCN とサブネットを選ぶ
  - PAYG にするときは、Budgets で予算のアラートを0円より少し上に設定し、無料枠を超えたらすぐ気づけるようにする
  - PAYG にしても作れないときは、チームで相談して Cloudflare Containers などのコンテナの実行環境に移す。Dockerfile はそのまま使える
- パブリック IP は VM を止めても変わらないが、作り直すと変わる。そのときは DNS の A レコードを向け直す

A1 の無料枠は、アカウントの種類によらず月 1,500 OCPU時間・9,000 GB時間（常に起動して 2 OCPU・12 GB 分）。なので、1 OCPU・4 GB なら枠の半分以下に収まる。東京リージョンは無料の VM の在庫切れが多いと報告されている。公式の回避策は「別の可用性ドメインを試す」「時間を置く」「PAYG にする」の3つだが、東京リージョンは可用性ドメインが1つなので、使えるのは後の2つになる（[Always Free Resources](https://docs.oracle.com/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)）。

## アイドルで回収されないようにするとき

- 起動して1日ほどたったら、インスタンスの Metrics でメモリの使用率を確かめる
  - 20%以上なら、そのままでよい
  - 20%未満が続くときは、Edit → Shape でメモリを減らす（たとえば 4 GB → 2 GB。再起動が要る）か、PAYG にする
- CPU とネットワークは、デモの日以外は20%に届かない前提で考える

OCI は、7日間で CPU（95パーセンタイル）・ネットワーク・メモリの使用率がすべて20%未満の Always Free の VM を、アイドルとみなして回収することがある。どれか1つが20%以上なら回収されない。この API は普段ほとんどリクエストを受けないので、CPU とネットワークは基準を超えない。頼れるのはメモリだけだ。手元で確かめたところ、SigLIP 2 のモデルを読み込んでも、Python のプロセスは約 270 MB しか使わなかった。1 OCPU・4 GB の VM で api を起動したときは、VM 全体で約 690 MB（約18%）だった。なので、メモリを大きく割り当てるほど使用率が下がって、回収されやすくなる。公式の説明は回収の対象を「Always Free の VM」としていて、PAYG にした後も当てはまるかは書かれていない。

## ポートを開けるとき

- OCI のセキュリティリストに、80 番と 443 番を開けるルールを足す
  - Networking → Virtual cloud networks → 作った VCN → Security → Default Security List → Add Ingress Rules
  - Source CIDR `0.0.0.0/0`、IP Protocol TCP、Destination Port `80` と `443` の2つ
- VM の中の iptables でも、80 番と 443 番を開ける
  - OCI の Ubuntu は、初期状態で SSH 以外を拒否する iptables のルールを持っている。セキュリティリストだけ開けても届かない
  - 拒否するルール（`REJECT`）より前に足す

```sh
sudo iptables -L INPUT --line-numbers   # REJECT の行の番号を確かめる（初期状態では 5 か 6）
sudo iptables -I INPUT <REJECT の行の番号> -p tcp -m state --state NEW --dport 80 -j ACCEPT
sudo iptables -I INPUT <REJECT の行の番号> -p tcp -m state --state NEW --dport 443 -j ACCEPT
sudo netfilter-persistent save          # 再起動しても消えないように保存する
```

- 保存は Docker を入れる前に済ませる。Docker を入れた後は `netfilter-persistent save` を流さない
- ufw は有効にしない

Docker は自分の iptables のルールを足すので、Docker を入れた後に保存し直すと、そのルールまで保存されて次の起動でぶつかることがある。ufw を使わないのも、OCI の iptables のルールとぶつかるためだ。

## Docker を入れるとき

[Docker の公式の手順](https://docs.docker.com/engine/install/ubuntu/)どおり、apt のリポジトリから入れる。

```sh
sudo apt-get update
sudo apt-get install -y ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker ubuntu   # 入り直すと sudo なしで docker を使える
```

## 初めて起動するとき

1. Cloudflare DNS で、API のサブドメイン（本番は `co-chaba-api.hirasaka46.cc`）の A レコードを VM のパブリック IP に向ける
   - Proxy status は **DNS only**（灰色の雲）にする。Caddy が Let's Encrypt から直接証明書を取るため
2. リポジトリを `/opt/team-c` に置く。systemd の設定がこの場所を前提にしている

   ```sh
   sudo install -d -o ubuntu -g ubuntu /opt/team-c
   git clone https://github.com/team411-uec/ca-hackathon-2026-team-c.git /opt/team-c
   ```

3. `deploy/.env` を作って値を入れる。権限は本人だけが読めるようにする

   ```sh
   cd /opt/team-c/deploy
   cp .env.example .env
   chmod 600 .env
   ```

   - `API_DOMAIN`：手順1のサブドメイン
   - `DATABASE_URL`：Supabase のダッシュボードの Connect → **Session pooler** の URI（ポート 5432）
   - `INTERNAL_JOB_TOKEN`：`openssl rand -hex 32` で作る
   - ほかの値は `architecture.md` の「環境変数（FastAPI）」を見る。まだ使わないものは空でよい

4. 起動する。初回はイメージのビルドがあるので数分かかる

   ```sh
   docker compose up -d --build
   docker compose ps            # api が healthy、caddy が Up になる
   ```

5. 外から確かめる

   ```sh
   curl https://co-chaba-api.hirasaka46.cc/health      # {"status":"ok"}
   curl https://co-chaba-api.hirasaka46.cc/health/db   # {"database":"ok"}
   ```

- `/health/db` が 503 のとき：`DATABASE_URL` を見直す
- 証明書が取れないとき：`docker compose logs caddy` を見る。DNS が VM を向いているか、80 番が外から届くかを確かめる

DB を接続プーラーにするのは、Supabase に直接つなぐ接続が IPv6 しか受けず、VCN の初期設定には IPv6 がないためだ。プーラーのうち Session pooler にするのは、Supabase が IPv4 だけの常に起動しているサーバーに勧めているのがこちらだからだ。なお `apps/backend/src/server/shared/db.py` は、Transaction pooler でも動くように、サーバー側のプリペアドステートメントを使わない設定にしてある。

## 在庫切れ通知の定期実行を入れるとき

- `POST /internal/jobs/stock-alerts`（#62）ができてから入れる。それまでは呼んでも 404 になる
- systemd の service と timer をコピーして有効にする

```sh
sudo cp /opt/team-c/deploy/systemd/team-c-stock-alerts.* /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now team-c-stock-alerts.timer
systemctl list-timers team-c-stock-alerts.timer        # 次に動く時刻
sudo systemctl start team-c-stock-alerts.service       # 今すぐ1回動かす
journalctl -u team-c-stock-alerts.service -n 20        # 結果
```

- 送る時刻は毎日 9:00（日本時間、仮）。VM が止まっていて逃したときは、起動したあとに1回送る
- `stock-alerts.sh` は、api の `/health` が返るまで待ってから送る（10秒おきに30回まで）
  - 送る POST はやり直さない。失敗したときは `journalctl` で確かめて、手で1回動かす
- トークンは、systemd が `deploy/.env` から渡す。`stock-alerts.sh` は、ヘッダーを標準入力から curl に渡す
- 内部 API は `127.0.0.1:8000` で呼ぶ。Caddy は `/internal` 以下に 404 を返すので、外からは呼べない

`/health` を待つのは、VM の起動直後やデプロイの途中は api がまだ受け付けず、逃した分の実行がすぐ失敗するからだ。POST をやり直さないのは、送ったかどうか分からないまま二重に通知しないためだ。ヘッダーを標準入力から渡すのは、トークンがプロセスの一覧に出ないようにするためだ。

## 新しい版に更新するとき

```sh
cd /opt/team-c
git pull
cd deploy
docker compose up -d --build
docker image prune -f   # 古いイメージを消して、ディスクを空ける
```

- `deploy/systemd/` を変えたときは、コピーと `daemon-reload` もやり直す
- ログは `docker compose logs -f api` で見る
