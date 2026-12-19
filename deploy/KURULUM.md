# Sunucuda kurulum ve çalıştırma

Hedef: `docker compose` ile PostgreSQL + backend + frontend + Nginx tek sunucuda; adres `https://group11.gdgoncampusyu.com`.

> **Sırlar:** sunucu şifresi, API anahtarı ve veritabanı şifresi hiçbir dosyaya ya da commit'e yazılmaz. Yalnız sunucudaki `.env` dosyasında durur (`.gitignore`'da).

## Yapı

Sunucu (Ubuntu 26.04) hazır gelir: kendi nginx'i 80/443'te çalışır ve Certbot `group11.gdgoncampusyu.com` için sertifikayı almıştır. Bu nginx önde kalır:

```
İnternet ──443──> sunucu nginx'i (HTTPS, deploy/sunucu-nginx.conf)
                     └──> 127.0.0.1:8080 Docker nginx (deploy/nginx.conf)
                              ├── /      -> frontend
                              └── /api/  -> backend -> db
```

SSE için iki nginx'te de `proxy_buffering off` ve `proxy_read_timeout 300s` var. Veritabanı ve backend yalnız Docker iç ağında; Docker nginx'i yalnız `127.0.0.1`'den dinler.

| Dosya | Ne |
|---|---|
| `docker-compose.yml` | `db` (PostgreSQL 16), `backend` (FastAPI), `frontend` (Vite derlemesi), `nginx` |
| `deploy/backend.Dockerfile` | Python 3.12, `uvicorn app.main:app`, root olmayan kullanıcı |
| `deploy/frontend.Dockerfile` | Node 22 ile `npm run build`, çıktıyı küçük bir Nginx sunar |
| `deploy/sunucu-nginx.conf` | Sunucunun kendi nginx'i: HTTPS + Docker'a yönlendirme |
| `deploy/nginx.conf` + `deploy/nginx-konumlar.conf` | Docker nginx'i: `/` → frontend, `/api/` → backend |
| `deploy/nginx-https.conf` | Yalnız sunucuda başka nginx yoksa (Ek) |

Komutlar `root` olarak çalıştırılır (sunucuya root ile bağlanılıyor). Bağlantı koparsa: `ssh -o ServerAliveInterval=30 root@group11.gdgoncampusyu.com`.

## 1. Sertleştir

```bash
passwd                                  # varsayılan şifreyi değiştir
apt update && apt install -y ufw fail2ban
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable
ufw status
systemctl enable --now fail2ban
```

`ufw enable`'dan **önce** `OpenSSH` izni verilmeli, yoksa SSH bağlantısı kesilir.

## 2. Docker kur

```bash
apt install -y docker.io docker-compose-v2 git
systemctl enable --now docker
docker compose version
```

## 3. Repoyu çek

Repo 19:00'a kadar özel. Sunucuya yalnız okuma yetkili bir **deploy key** ekleyin:

```bash
ssh-keygen -t ed25519 -N "" -f ~/.ssh/prova_deploy -C "prova-sunucu"
cat ~/.ssh/prova_deploy.pub
```

Çıktıyı repo yöneticisi GitHub → repo → Settings → Deploy keys → Add deploy key ile ekler (yazma izni kapalı). Sonra:

```bash
cat >> ~/.ssh/config <<'EOF'
Host github.com
  IdentityFile ~/.ssh/prova_deploy
  IdentitiesOnly yes
EOF
git clone git@github.com:ThisTugi/ProvaSinifi.git /opt/ProvaSinifi
cd /opt/ProvaSinifi
```

Repo public olduktan sonra `https://` adresiyle de çekilebilir.

## 4. `.env` dosyasını oluştur

```bash
cd /opt/ProvaSinifi
cp .env.example .env
chmod 600 .env
echo "POSTGRES_PASSWORD=$(openssl rand -hex 16)" >> .env
echo "CORS_ORIGINS=https://group11.gdgoncampusyu.com" >> .env
nano .env                               # LLM_* alanlarını doldur
```

- `LLM_API_KEY`, `LLM_MODEL_GUCLU`, `LLM_MODEL_UCUZ`, `LLM_BASE_URL`: sağlayıcıdan. Claude modellerinde ayrıca `LLM_JSON_MODU=false` ve `LLM_SICAKLIK=false` gerekir (yoksa 400).
- `DATABASE_URL`'i elle doldurmaya gerek yok: compose onu `POSTGRES_PASSWORD`'dan kurar.
- İsteğe bağlı: `POSTGRES_USER`, `POSTGRES_DB` (varsayılan `prova`).

## 5. Docker yığınını başlat

Frontend klasörü henüz yoksa (boş iskelet):

```bash
docker compose up -d --build db backend nginx
```

`frontend/` geldikten sonra hepsi:

```bash
docker compose up -d --build
```

Kontrol:

```bash
docker compose ps                           # hepsi running / healthy
curl -s http://127.0.0.1:8080/api/health    # {"durum":"ok", ...}
```

## 6. Sunucu nginx'ini Docker'a bağla

Varsayılan siteyi kapatıp Prova sitesini açar (varsayılan dosya `sites-available`'da yedek olarak kalır):

```bash
cp /opt/ProvaSinifi/deploy/sunucu-nginx.conf /etc/nginx/sites-available/prova
ln -sf /etc/nginx/sites-available/prova /etc/nginx/sites-enabled/prova
rm /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
```

`nginx -t` hata verirse `reload` çalışmaz, site eski hâliyle açık kalır. Geri almak için:

```bash
rm /etc/nginx/sites-enabled/prova
ln -s /etc/nginx/sites-available/default /etc/nginx/sites-enabled/default
systemctl reload nginx
```

## 7. Dışarıdan kontrol

```bash
curl -s https://group11.gdgoncampusyu.com/api/health
curl -sI http://group11.gdgoncampusyu.com | head -3      # 301 -> https
certbot renew --dry-run                                  # sertifika yenileme hâlâ çalışıyor mu
```

Frontend yokken `/` adresi "Arayüz hazırlanıyor" sayfasını gösterir.

SSE akışı tamponlanmadan geliyor mu (olaylar tek tek görünmeli, sonda topluca değil):

```bash
curl -N https://group11.gdgoncampusyu.com/api/calisma/<calisma_id>/akis
```

## 8. Güncelleme

```bash
cd /opt/ProvaSinifi
git pull
docker compose up -d --build
docker image prune -f
```

`deploy/sunucu-nginx.conf` değiştiyse 6. adımdaki `cp` ve `nginx -t && systemctl reload nginx` tekrarlanır.

## LLM anahtarı gelince

```bash
cd /opt/ProvaSinifi
nano .env                                   # LLM_API_KEY, LLM_MODEL_GUCLU, LLM_MODEL_UCUZ, LLM_BASE_URL
docker compose up -d backend                # yeni .env ile yeniden başlar
curl -s http://127.0.0.1:8080/api/health    # "llm_ayarli": true
docker compose exec backend python -m scripts.llm_deneme      # 3 çağrılık bağlantı denemesi
docker compose exec backend python -m scripts.karsit_testi    # Karşıt testi (~18 çağrı, ~1 dk)
```

Karşıt testinin son satırı: `FİKİR KESİN`, `B PLANI düşünülmeli` ya da `KARAR VERİLEMEDİ` (API hatası).

## Sorun giderme

| Belirti | Bakılacak yer |
|---|---|
| `POSTGRES_PASSWORD .env icinde ayarlanmali` | `.env`'de `POSTGRES_PASSWORD` yok (4. adım). |
| `env file .env not found` | Repo kökünde `.env` yok (4. adım). |
| Dışarıdan 502 | Docker nginx'i ayakta mı: `docker compose ps`, `curl -s http://127.0.0.1:8080/api/health`. |
| `/api/...` 502, 8080 çalışıyor | `docker compose logs backend`; backend açılırken çöküyor olabilir. |
| `/` yer tutucu sayfayı gösteriyor | `frontend` konteyneri yok ya da çöktü: `docker compose logs frontend`. |
| SSE olayları sonda topluca geliyor | İki nginx'te de `proxy_buffering off` var mı; arada başka vekil/CDN var mı. |
| Veritabanını sıfırlamak | `docker compose down -v` (**tüm veriyi siler**). |

## Ek: sunucuda başka nginx yoksa

Docker nginx'i doğrudan 80/443'ü dinler. `.env`'e:

```
PROVA_HTTP=80
PROVA_HTTPS=443
```

Sertifika (alan adı sunucuyu göstermeli, önce HTTP ayarıyla `docker compose up -d`):

```bash
apt install -y certbot
mkdir -p /var/www/certbot
certbot certonly --webroot -w /var/www/certbot -d group11.gdgoncampusyu.com \
  --deploy-hook "docker compose -f /opt/ProvaSinifi/docker-compose.yml exec -T nginx nginx -s reload"
echo "NGINX_CONF=nginx-https.conf" >> .env
docker compose up -d nginx
```

## www adresi

`www.group11.gdgoncampusyu.com` da aynı sunucuya çözülür. Sertifikaya eklenir, sonra ana adrese yönlendirilir (CORS ve bağlantılar tek adreste kalsın diye):

```bash
certbot certonly --nginx --cert-name group11.gdgoncampusyu.com --expand \
  -d group11.gdgoncampusyu.com -d www.group11.gdgoncampusyu.com
cp /opt/ProvaSinifi/deploy/sunucu-nginx.conf /etc/nginx/sites-available/prova
nginx -t && systemctl reload nginx
curl -sI https://www.group11.gdgoncampusyu.com | head -3   # 301 -> https://group11...
```

Sıra önemli: önce sertifika, sonra `cp`. Tersi yapılırsa www adresi sertifika uyarısı verir.
