# AI Destekli Uçuş Karar Destek Sistemi (FDSS)

FDSS, uçuş öncesi operasyon kararlarını daha güvenli ve anlaşılır hale getirmek için geliştirilmiş web tabanlı bir karar destek uygulamasıdır. Sistem; canlı hava verisini, uçak durumunu, operasyon baskısını ve pilot insan faktörlerini birlikte değerlendirerek risk skoru, dispatch yorumu, faz bazlı risk ve aksiyon önerileri üretir.

## Kısa Özet

- Canlı METAR, TAF ve SIGMET verisi AviationWeather.gov üzerinden alınır.
- Risk motoru toplam riski `0-100` arasında hesaplar.
- Pilot öz değerlendirmesi insan faktörü riskine eklenir.
- What-if senaryoları ile riskin nasıl değiştiği görülebilir.
- Chat paneli, Gemini API anahtarı varsa yapay zekâ destekli yanıt verir.
- Gemini API yoksa uygulama bozulmaz; kural tabanlı güvenli yedek yanıt üretir.
- CI/CD için GitHub Actions ve Render deploy yapılandırması eklenmiştir.

## Bonus Özellikler

| Bonus | Durum | Açıklama |
|---|---|---|
| CI/CD pipeline | Hazır | `.github/workflows/ci-cd.yml` pull request ve push işlemlerinde derleme, unit test ve health smoke test çalıştırır. |
| Otomatik deploy | Hazır | `main` branch'e push sonrası `RENDER_DEPLOY_HOOK_URL` secret'ı varsa Render deploy hook tetiklenir. |
| Cloud deploy yapılandırması | Hazır | `render.yaml`, `Procfile` ve `app/main.py` ile Render/Railway tarzı ortamlara uyumlu giriş noktası eklendi. |
| Yapay zekâ API entegrasyonu | Hazır | `FDSS_GEMINI_API_KEY` veya `GEMINI_API_KEY` verilirse chat yanıtları Google Gemini API ile zenginleşir. |
| Git Flow dokümantasyonu | Hazır | Branch hiyerarşisi ve release akışı README içinde sade şekilde anlatıldı. |

## Proje Nasıl Çalışır?

1. Kullanıcı kalkış, varış ve alternate ICAO kodlarını girer.
2. Backend canlı hava verisini AviationWeather.gov API üzerinden çeker.
3. Risk motoru hava, uçak, operasyon ve insan faktörlerini puanlar.
4. Dashboard toplam risk skorunu, dispatch durumunu ve kritik önerileri gösterir.
5. Kullanıcı senaryo butonlarıyla olası kötüleşmeleri test edebilir.
6. Chat paneli soruları yanıtlar; Gemini API aktifse gerçek AI çıktısı ekranda gösterilir.

## Kurulum

### 1. Projeyi aç

```bash
cd proje1
```

### 2. Uygulamayı çalıştır

Windows için en kolay yol:

```bash
python run.py
```

Bu komut yerel `.venv` klasörünü hazırlar, sunucuyu başlatır ve tarayıcıyı açar.

Manuel çalıştırmak istersen:

```bash
python -m app.main
```

Varsayılan adres:

```text
http://127.0.0.1:8765
```

Cloud ortamlarında `PORT` ve `HOST` environment variable değerleri otomatik okunur.

## Yapay Zekâ API Ayarı

Gemini API kullanmak için ortam değişkeni ekle:

```bash
FDSS_GEMINI_API_KEY=senin_api_anahtarin
```

Alternatif olarak şu isim de desteklenir:

```bash
GEMINI_API_KEY=senin_api_anahtarin
```

Model değiştirmek istersen:

```bash
FDSS_GEMINI_MODEL=gemini-2.5-flash
```

API anahtarı yoksa sistem kapanmaz. Chat ekranında "kural tabanlı yedek mod" görünür ve güvenli varsayılan yanıtlar verilir.

## CI/CD ve Deploy

### Render dosyasi nedir?

`render.yaml`, Render platformuna bu projeyi nasil kurup nasil calistiracagini anlatan ayar dosyasidir. Render bu dosyayi okuyarak web servisini olusturur, build komutunu calistirir, uygulamayi baslatir ve `/api/v1/health` ile saglik kontrolu yapar.

Bu projedeki onemli alanlar:

```yaml
buildCommand: python -m pip install --upgrade pip && python -m pip install -r requirements.txt
startCommand: python -m app.main
healthCheckPath: /api/v1/health
```

Anlami basitce sudur:

1. Bagimliliklari kur.
2. Uygulamayi `python -m app.main` ile baslat.
3. Servis ayakta mi diye `/api/v1/health` adresini kontrol et.

### En Basit Canliya Alma Rehberi

1. Projeyi GitHub'a yukle.
2. Render hesabi ac ve GitHub hesabini bagla.
3. Render panelinde `New +` butonuna bas.
4. `Blueprint` secenegini sec.
5. Bu projenin GitHub reposunu sec.
6. Render, repodaki `render.yaml` dosyasini otomatik okuyacak.
7. Servisi olustururken environment variable olarak sunu ekle:

```text
FDSS_GEMINI_API_KEY=senin_gemini_api_anahtarin
```

8. Deploy baslat.
9. Build bitince Render sana su tarz bir canli adres verir:

```text
https://fdss-flight-decision-support.onrender.com
```

10. Canli adresi ac ve su endpoint'i kontrol et:

```text
https://CANLI-ADRES/api/v1/health
```

Cevapta `"status": "ok"` gorunuyorsa sistem canlidir.

### GitHub Actions Otomatik Deploy

Workflow dosyasi:

```text
.github/workflows/ci-cd.yml
```

Pipeline asamalari:

1. Repo checkout edilir.
2. Python 3.12 kurulur.
3. Kaynak kod `compileall` ile derlenir.
4. Unit testler calistirilir.
5. `/api/v1/health` endpoint'i ile HTTP smoke test yapilir.
6. `main` branch'e push geldiyse deploy hook tetiklenir.

Render deploy hook ile otomatik deploy icin:

1. Render servis paneline gir.
2. `Settings` bolumunden `Deploy Hook` URL'sini kopyala.
3. GitHub reposunda `Settings > Secrets and variables > Actions` bolumune gir.
4. `New repository secret` ile su secret'i ekle:

```text
RENDER_DEPLOY_HOOK_URL=render_deploy_hook_adresi
```

Bundan sonra `main` branch'e merge/push yapilinca GitHub Actions once testleri calistirir, sonra Render deploy hook'u cagirir.

### Sunumda Ne Soylenecek?

Kisa sunum cumlesi:

> Projede `render.yaml` ile cloud deploy altyapisi hazirlandi. GitHub Actions pipeline'i PR ve push islemlerinde derleme, unit test ve health kontrolu yapiyor. `main` branch'e basarili gecisten sonra Render deploy hook ile canli ortam otomatik guncelleniyor. AI API anahtari GitHub/Render secret olarak tutuluyor, kod icine yazilmiyor.

### Teslimde Doldurulacak Linkler

```text
Production URL: https://...
GitHub Repository: https://github.com/...
GitHub Actions: https://github.com/.../actions
```

## Git Flow Kullanımı

Bu proje için önerilen branch yapısı:

```text
main        -> Yayına hazır kararlı sürüm
develop     -> Geliştirme entegrasyon branch'i
feature/*   -> Yeni özellik branch'leri
release/*   -> Sunum/teslim öncesi release hazırlığı
hotfix/*    -> Canlı sürümdeki acil düzeltmeler
```

Örnek akış:

```bash
git checkout develop
git checkout -b feature/ai-status-panel
git add .
git commit -m "AI durum paneli eklendi"
git push origin feature/ai-status-panel
```

Sonra GitHub üzerinden pull request açılır. PR önce `develop` branch'ine alınır. Teslim sürümü hazırlanırken `release/v1.0` açılır ve testlerden sonra `main` branch'ine merge edilir.

## API Endpointleri

| Method | Endpoint | Açıklama |
|---|---|---|
| GET | `/api/v1/health` | Servis sağlık kontrolü ve AI durum bilgisini döndürür. |
| GET | `/api/v1/ai-status` | Gemini entegrasyonunun aktif olup olmadığını gösterir. |
| GET | `/api/v1/overview` | Dashboard için uçuş, hava ve risk özetini döndürür. |
| GET | `/api/v1/assess` | Güncel risk değerlendirmesini üretir. |
| POST | `/api/v1/flight` | Kalkış, varış ve alternate ICAO kodlarını günceller. |
| POST | `/api/v1/simulate` | Seçilen senaryoya göre risk farkını hesaplar. |
| POST | `/api/v1/pilot-assessment` | Pilot öz değerlendirmesini risk hesabına ekler. |
| POST | `/api/v1/chat` | AI veya yedek kural motoru ile karar destek yanıtı üretir. |

## Proje Yapısı

```text
app/
  core/              Temel ayarlar ve örnek veri
  models/            ORM model katmanı
  repositories/      Repository pattern veri erişim katmanı
  services/          Risk, hava, senaryo, pilot ve chat servisleri
  server.py          HTTP API ve statik frontend servisi
  main.py            Cloud uyumlu başlatma noktası
frontend/
  index.html         Dashboard arayüzü
  assets/app.js      Frontend davranışları
  assets/styles.css  Tasarım dosyası
tests/
  test_risk_engine.py Unit test örneği
.github/workflows/
  ci-cd.yml          Build, test ve deploy pipeline
render.yaml          Render cloud deploy yapılandırması
Procfile             Railway/Render tarzı platformlar için web process
run.py               Yerel tek komutla çalıştırma
```

## Kullanılan Teknolojiler

- Python 3.12+
- Vanilla JavaScript
- HTML/CSS
- AviationWeather.gov API
- Google Gemini API
- SQLAlchemy ORM altyapısı
- GitHub Actions
- Render/Railway uyumlu deploy yapılandırması

## Test

Unit testleri çalıştırmak için:

```bash
python -m unittest discover -s tests
```

Kaynak kod derleme kontrolü:

```bash
python -m compileall app run.py
```

Health endpoint kontrolü:

```bash
curl http://127.0.0.1:8765/api/v1/health
```

## Sunuma Hazır Kontrol Listesi

- Uygulama `python run.py` ile yerelde açılıyor.
- Dashboard canlı hava verisini, risk skorunu ve dispatch sonucunu gösteriyor.
- AI chat paneli Gemini API varsa canlı AI, yoksa yedek kural modu ile çalışıyor.
- Bonus CI/CD dosyası `.github/workflows/ci-cd.yml` içinde hazır.
- Cloud deploy dosyaları `render.yaml`, `Procfile` ve `app/main.py` içinde hazır.
- API anahtarı koda yazılmıyor; `.env`, GitHub Secrets veya Render Environment üzerinden veriliyor.
- Sunumda canlı link, GitHub repo linki ve GitHub Actions ekranı gösterilmeli.

## Teslim Notları

- API anahtarları koda yazılmaz; GitHub Secrets veya platform environment variables üzerinden verilir.
- `main` branch her zaman sunuma/yayına hazır kabul edilir.
- CI/CD pipeline PR açıldığında otomatik test yapar.
- Canlı deploy URL'si teslim raporuna ve bu README'deki ilgili alana eklenmelidir.
