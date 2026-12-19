# Sunucuda kurulum ve çalıştırma

Hedef: `docker compose` ile PostgreSQL + backend + frontend + Nginx tek sunucuda; adres `group11.gdgoncampusyu.com`.

> **Sırlar:** sunucu şifresi, API anahtarı ve veritabanı şifresi hiçbir dosyaya ya da commit'e yazılmaz. Yalnız sunucudaki `.env` dosyasında durur (`.gitignore`'da).

## Dosyalar

| Dosya | Ne |
|---|---|
| `docker-compose.yml` | `db` (PostgreSQL 16), `backend` (FastAPI), `frontend` (Vite derlemesi), `nginx` |
| `deploy/backend.Dockerfile` | Python 3.12, `uvicorn app.main:app`, root olmayan kullanıcı |
| `deploy/frontend.Dockerfile` | Node 22 ile `npm run build`, çıktıyı küçük bir Nginx sunar |
| `deploy/nginx.conf` | HTTP (ilk kurulum, sertifika alma) |
| `deploy/nginx-https.conf` | HTTPS + HTTP'den yönlendirme |
| `deploy/nginx-konumlar.conf` | Ortak yönlendirme: `/` → frontend, `/api/` → backend; SSE için `proxy_buffering off`, `proxy_read_timeout 300s` |

Dışarı yalnız Nginx açılır (80, 443). Veritabanı ve backend yalnız Docker iç ağında.

## 1. Sunucuya bağlan ve sertleştir

```bash
ssh <kullanici>@<sunucu-ip>
passwd                      # varsayılan şifreyi değiştir
sudo apt update && sudo apt upgrade -y
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo apt install -y fail2ban # SSH kaba kuvvet koruması (varsayılan ayar yeterli)
```

## 2. Docker kur (Ubuntu)

```bash
sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER
# Oturumu kapatıp yeniden bağlan, sonra:
docker compose version
```

## 3. Repoyu çek

Repo 19:00'a kadar özel. Sunucuya yalnız okuma yetkili bir **deploy key** ekleyin:

```bash
ssh-keygen -t ed25519 -N "" -f ~/.ssh/prova_deploy -C "prova-sunucu"
cat ~/.ssh/prova_deploy.pub   # GitHub → repo → Settings → Deploy keys → Add (yazma izni kapalı)
cat >> ~/.ssh/config <<'EOF'
Host github.com
  IdentityFile ~/.ssh/prova_deploy
  IdentitiesOnly yes
EOF
git clone git@github.com:ThisTugi/ProvaSinifi.git ~/ProvaSinifi
cd ~/ProvaSinifi
```

Deploy key'i yalnız repo yöneticisi ekleyebilir. Repo public olduktan sonra `https://` adresiyle de çekilebilir.

## 4. `.env` dosyasını oluştur

```bash
cp .env.example .env
chmod 600 .env
openssl rand -hex 16          # çıktıyı POSTGRES_PASSWORD olarak kullan
nano .env
```

`.env.example`'daki alanlara ek olarak şunları girin:

```
POSTGRES_PASSWORD=<openssl çıktısı>
CORS_ORIGINS=https://group11.gdgoncampusyu.com
```

- `LLM_API_KEY`, `LLM_MODEL_GUCLU`, `LLM_MODEL_UCUZ`, `LLM_BASE_URL`: sağlayıcıdan.
- `DATABASE_URL`'i elle doldurmaya gerek yok: compose onu `POSTGRES_PASSWORD`'dan kurar. Şifrede `@ : / #` gibi karakterler olmasın (hex çıktısı uygundur).
- İsteğe bağlı: `POSTGRES_USER`, `POSTGRES_DB` (varsayılan `prova`), `NGINX_CONF` (5. adım).

## 5. Başlat

Frontend klasörü henüz yoksa (boş iskelet):

```bash
docker compose up -d --build db backend nginx
```

`frontend/` geldikten sonra hepsi:

```bash
docker compose up -d --build
```

Frontend yokken `/` adresi "Arayüz hazırlanıyor" yer tutucu sayfasını gösterir; `/api/...` çalışır.

## 6. Kontrol

```bash
docker compose ps                         # hepsi running / healthy
curl -s http://localhost/api/health       # {"durum":"ok", "llm_ayarli": true, ...}
docker compose logs -f backend            # hata var mı
```

Dışarıdan: `http://group11.gdgoncampusyu.com/api/health`.

SSE akışı tamponlanmadan geliyor mu (olaylar tek tek görünmeli, sonda topluca değil):

```bash
curl -N http://localhost/api/calisma/<calisma_id>/akis
```

## 7. HTTPS (Let's Encrypt)

Alan adının A kaydı sunucuyu göstermeli ve HTTP ayarıyla Nginx çalışıyor olmalı.

```bash
sudo apt install -y certbot
sudo mkdir -p /var/www/certbot
sudo certbot certonly --webroot -w /var/www/certbot -d group11.gdgoncampusyu.com \
  --deploy-hook "docker compose -f $HOME/ProvaSinifi/docker-compose.yml exec -T nginx nginx -s reload"
echo "NGINX_CONF=nginx-https.conf" >> .env
docker compose up -d nginx
curl -sI http://group11.gdgoncampusyu.com | head -3   # 301 → https
```

Sertifika yenileme `certbot` paketinin zamanlayıcısıyla otomatik olur; `--deploy-hook` Nginx'i yeniden yükler.

## 8. Güncelleme

```bash
cd ~/ProvaSinifi
git pull
docker compose up -d --build
docker image prune -f
```

## Sorun giderme

| Belirti | Bakılacak yer |
|---|---|
| `POSTGRES_PASSWORD .env icinde ayarlanmali` | `.env`'de `POSTGRES_PASSWORD` yok. |
| `env file .env not found` | Repo kökünde `.env` yok (4. adım). |
| `/api/...` 502 | `docker compose logs backend`; backend açılırken çöküyor olabilir. |
| `/` yer tutucu sayfayı gösteriyor | `frontend` konteyneri yok ya da çöktü: `docker compose logs frontend`. |
| SSE olayları sonda topluca geliyor | Arada başka bir vekil/CDN var mı; backend yanıtına `X-Accel-Buffering: no` başlığı eklenebilir. |
| Veritabanını sıfırlamak | `docker compose down -v` (**tüm veriyi siler**). |
