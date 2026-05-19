# Barkod Arama Sistemi (Barcode Lookup with ERP Fallback)

Türkiye pazarına özel, çevrimiçi arama + LLM web arama + isteğe bağlı ERP entegrasyonu ile ürün barkodu bulma sistemi.

```text
ürün_adı
→ Önce ERP'de ara (isteğe bağlı)
→ ERP'de ürün varsa ERP barkodunu döndür
→ Yoksa çevrimiçi barkod arama sürecini çalıştır
→ JSON/XML olarak kaynak, güven skoru, adaylar, süreç izi ve görsel barkod döndür
```

## Özellikler

- **Türkçe İnternet Araması**: Tüm modeller Türkiye odaklı web araması yapar
- **4 Arama Modu**: Kural tabanlı, DeepSeek Yargıç, OpenRouter Web Arama, Qwen Web Arama
- **e-Fatura Desteği**: UBL formatında e-fatura XML'i yükleyip tüm ürünlerin barkodlarını otomatik bulma
- **XML Giriş/Çıkış**: Tüm API uç noktaları hem JSON hem XML destekler
- **Görsel Barkod**: Bulunan barkodlar otomatik olarak taranabilir barkod görseli olarak gösterilir
- **ERP Entegrasyonu**: SQL veritabanı bağlantısı ile dahili ürün veritabanı araması

## Arama Modları

| Mod | Arama Kaynağı | LLM | Açıklama |
|-----|---------------|-----|----------|
| `rule_based` | Harici arama sağlayıcı | Hayır | Regex çıkarma + belirleyici puanlama |
| `deepseek_judge` | Harici arama sağlayıcı | Evet | Önce ara, sonra DeepSeek en iyi adayı seçsin |
| `qwen_judge` | Harici arama sağlayıcı | Evet | Önce ara, sonra Qwen en iyi adayı seçsin |
| `openrouter_web_search` | LLM-natif | Evet | OpenRouter doğrudan web araması yapar |
| `qwen_web_search` | LLM-natif | Evet | Qwen dahili web arama aracı |

**Varsayılan:** `deepseek_judge` — Türkçe interneti arar ve DeepSeek en iyi barkod adayını seçer.

**Not:** `rule_based`, `deepseek_judge` ve `qwen_judge` modları için `SEARCH_PROVIDER` (serper/google_cse/serpapi) API anahtarı gerekir. `openrouter_web_search` ve `qwen_web_search` harici arama sağlayıcısı gerektirmez.

## Hızlı Başlangıç (Yerel Geliştirme)

```bash
# 1. Ortam değişkenlerini yapılandır
cp apps/api/.env.example apps/api/.env
# apps/api/.env dosyasını düzenleyin — API anahtarlarınızı ekleyin

# 2. Her şeyi başlatın
./run_dev.sh
```

Geliştirme betiği API'yi 9001 portunda, web'i 3001 portunda başlatır.

## Ön Uç (Frontend) Kullanım Kılavuzu

Web arayüzüne `http://localhost:3001` adresinden erişebilirsiniz. Arayüzde iki ana sekme bulunur:

### 1. Tekli Arama Sekmesi

Bu sekme tek bir ürün için barkod aramanızı sağlar.

**Kullanım adımları:**
1. **Ürün adı girin** — Örneğin: `Ülker Çokoprens` veya `DORE SADE KRE.DOL.ÇİK.BİSK.86Gx24`
2. **Arama şeklini ayarlayın** — "Ürünü nasıl arayalım?" alanına istediğiniz sorgu kelimesini yazın (varsayılan: `barkodu nedir`)
3. **Mod seçin** — Sol panelden 4 moddan birini seçin
4. **Aratın** — Arama butonuna tıklayın veya Enter tuşuna basın

**Arama önizlemesi:** Ürün adı girildikçe altta canlı olarak arama cümlesini görebilirsiniz:
```
Arama: Ülker Çokoprens barkodu nedir
```

**Sonuç ekranı:**
- **Barkod** ve görsel barkod görseli (jsbarcode ile otomatik oluşturulur)
- **Güven skoru** — 0-1 arası eşleşme güveni
- **Durum** — Eşleşti / Bulunamadı / İnceleme / Hata
- **Adaylar** — Bulunan tüm barkod adayları puanlarıyla
- **Süreç** — Adım adım arama süreci (mod seçimi → sorgu oluşturma → aday çıkarma → LLM değerlendirme)
- **Ham JSON** — Sağ panelde ham API yanıtı

**Canlı Sorgu Önizlemesi:** Ürün adı girildikçe altta arama cümlesi canlı olarak gösterilir:
```
Arama: Ülker Çokoprens barkodu nedir
```

**Aday Seçimi:** Sonuç ekranındaki "Adaylar" bölümünden doğru barkodu seçebilirsiniz. Her adaya tıklayarak barkod görseli, numarası ve güven skoru anında güncellenir. Seçtiğiniz aday yeşil arka planla vurgulanır.

**Temizle:** Sonuçların üzerindeki "Temizle" butonu ile arama sonuçlarını, ürün adını ve ham JSON'u sıfırlayabilirsiniz.

**Karşılaştırma Modu:** Sağ üstteki "Karşılaştırma kapalı/açık" butonu ile tüm 4 modu aynı anda çalıştırıp sonuçlarını yan yana karşılaştırabilirsiniz.

### 2. e-Fatura Yükle Sekmesi

UBL formatındaki e-fatura XML dosyalarını sürükleyip bırakarak veya tıklayarak seçerek tüm ürünlerin barkodlarını otomatik bulabilirsiniz.

**Kullanım adımları:**
1. **Arama modeli seçin** — Sekmenin üstündeki dropdown ile 4 moddan birini seçin (varsayılan: DeepSeek Yargıç)
2. **e-Fatura XML yükle** — `.xml` dosyasını sürükleyip bırakın veya tıklayarak seçin
3. **Dosya bilgisi** — Seçilen dosyanın adı ve boyutu gösterilir
4. **Barkodları Bul** butonuna tıklayın

**Sonuç ekranı:**
- **Fatura Özeti** — Fatura no, tarih, gönderen, alıcı, toplam tutar, KDV
- **Temizle butonu** — Fatura özetinin sağ üst köşesinde; tıklayarak sonuçları sıfırlayıp yeni fatura yükleyebilirsiniz
- **Özet rozetleri** — Eşleşti / Bulunamadı / Mevcut Barkod sayıları
- **Ürün tablosu** — Her ürün için:
  - Sıra no, ürün adı, miktar, birim fiyat
  - **Mevcut Barkod** — Faturada zaten yazan barkod
  - **Onaylanan Barkod** — Sistem tarafından bulunan veya sizin seçtiğiniz barkod
  - **Adaylar** — "Seç (N)" butonu ile o ürün için bulunan tüm barkod adaylarını görebilir ve doğru olanı seçebilirsiniz
  - **Aday Seçimi** — Her aday tıklanabilir bir çiptir. Seçtiğiniz aday yeşil arka plan alır. Faturadaki mevcut barkodu veya "Barkod yok" seçeneğini de seçebilirsiniz

## API Referansı

Temel URL: `http://localhost:9000` (prodüksiyon) veya `http://localhost:9001` (geliştirme)

Tüm uç noktalar **JSON** (varsayılan) ve **XML** (`Content-Type: application/xml`) kabul eder.
Tüm uç noktalar `Accept: application/xml` gönderildiğinde **XML** döndürebilir.

---

### `POST /lookup` — Tek Ürün Barkod Arama

Bir ürün adı için barkod bulur.

#### JSON İstek (curl)

```bash
curl -X POST http://localhost:9000/lookup \
  -H "Content-Type: application/json" \
  -d '{
    "product_name": "Ülker Çokoprens",
    "query_word": "barkodu nedir",
    "mode": "deepseek_judge"
  }'
```

#### JSON İstek — Sadece Zorunlu Alan

```bash
curl -X POST http://localhost:9000/lookup \
  -H "Content-Type: application/json" \
  -d '{"product_name": "Ülker Çokoprens"}'
```

#### XML İstek (curl)

```bash
curl -X POST http://localhost:9000/lookup \
  -H "Content-Type: application/xml" \
  -d '<?xml version="1.0" encoding="UTF-8"?>
  <LookupRequest>
    <product_name>Ülker Çokoprens</product_name>
    <query_word>barkodu nedir</query_word>
    <mode>deepseek_judge</mode>
  </LookupRequest>'
```

#### XML Yanıt Alma (curl)

```bash
curl -X POST http://localhost:9000/lookup \
  -H "Content-Type: application/json" \
  -H "Accept: application/xml" \
  -d '{"product_name": "Ülker Çokoprens"}'
```

#### Yanıt Alanları

| Alan | Türkçe Açıklama |
|------|-----------------|
| `barcode` | Bulunan barkod (bulunamazsa null) |
| `confidence` | Güven skoru (0.0 ile 1.0 arası) |
| `status` | `matched` (eşleşti), `review` (inceleme), `not_found` (bulunamadı), `error` (hata) |
| `candidates` | Bulunan tüm barkod adayları puanlarıyla |
| `pipeline` | Arama sürecinin adım adım izi |
| `raw_model_output` | LLM yanıtı (LLM kullanılan modlarda) |
| `source` | Kaynak: `online_search`, `erp`, `online_search+llm` |

#### Örnek JSON Yanıt

```json
{
  "mode": "deepseek_judge",
  "product_name": "Ülker Çokoprens",
  "query": "Ülker Çokoprens barkodu nedir",
  "barcode": "8690504007807",
  "confidence": 0.815,
  "candidates": [
    {
      "barcode": "8690504007807",
      "barcode_type": "EAN13",
      "valid_checksum": true,
      "score": 0.815,
      "source": "online_search",
      "source_title": "Ülker Çokoprens Atıştırmalık 81 G - Migros Toptan",
      "source_url": "https://toptan.migros.com.tr/..."
    }
  ],
  "status": "matched",
  "source": "online_search",
  "pipeline": [
    {"stage": "mode", "status": "selected", "detail": "deepseek_judge: adaylara LLM değerlendirmesi yapılacak."},
    {"stage": "query_build", "status": "completed", "detail": "Sorgu varyantı 1/5, 5 aday üretti."},
    {"stage": "candidate_extraction", "status": "completed", "detail": "5 barkod adayı çıkarıldı.", "score": 0.815},
    {"stage": "llm_judge", "status": "matched", "detail": "DeepSeek: Birden fazla kaynaktan güçlü kanıtla en yüksek skorlu eşleşme.", "score": 0.815}
  ],
  "raw_model_output": {
    "barcode": "8690504007807",
    "confidence": 0.815,
    "status": "matched",
    "reason": "Birden fazla kaynaktan güçlü kanıt, tam ürün adı eşleşmesi ve geçerli kontrol toplamı."
  }
}
```

---

### `POST /compare` — Mod Karşılaştırma

Aynı ürünü birden fazla modda çalıştırıp sonuçları karşılaştırır.

#### JSON İstek (curl)

```bash
curl -X POST http://localhost:9000/compare \
  -H "Content-Type: application/json" \
  -d '{
    "product_name": "Ülker Çokoprens",
    "query_word": "barkodu nedir",
    "modes": ["rule_based", "deepseek_judge", "openrouter_web_search", "qwen_web_search"]
  }'
```

#### XML İstek (curl)

```bash
curl -X POST http://localhost:9000/compare \
  -H "Content-Type: application/xml" \
  -d '<?xml version="1.0" encoding="UTF-8"?>
  <CompareRequest>
    <product_name>Ülker Çokoprens</product_name>
    <modes>
      <mode>rule_based</mode>
      <mode>deepseek_judge</mode>
      <mode>openrouter_web_search</mode>
      <mode>qwen_web_search</mode>
    </modes>
  </CompareRequest>'
```

---

### `POST /invoice/lookup` — e-Fatura Barkod Arama

UBL formatında e-fatura XML dosyası yükleyip tüm ürünlerin barkodlarını bulur.

#### Dosya Yükleme (curl)

```bash
curl -X POST http://localhost:9000/invoice/lookup \
  -F "file=@fatura.xml" \
  -F "mode=deepseek_judge" \
  -F "query_word=barkodu nedir"
```

#### XML Yanıt Alma (curl)

```bash
curl -X POST http://localhost:9000/invoice/lookup \
  -H "Accept: application/xml" \
  -F "file=@fatura.xml" \
  -F "mode=deepseek_judge"
```

#### Yanıt Yapısı

```json
{
  "invoice": {
    "invoice_id": "JHB2026000009138",
    "issue_date": "2026-05-04",
    "supplier_name": "DİLEK GIDA ÜRETİM VE PAZARLAMA TİCARET A.Ş",
    "customer_name": "EKER AKARYAKIT A.Ş.",
    "total_amount": "6633.60",
    "tax_total": "1010.18",
    "currency": "TRY"
  },
  "lines": [
    {
      "line_number": 1,
      "product_name": "7Days Croissant Kakao Kremalı 24Adtx60g",
      "quantity": "10.00000000",
      "unit_price": "663.36000000",
      "line_total": "6633.6000000000000000",
      "existing_barcode": "7622202050947",
      "existing_seller_id": "4310644",
      "found_barcode": "7622202050947",
      "found_confidence": 0.85,
      "found_status": "matched",
      "found_source": "online_search",
      "candidates": [...],
      "pipeline": [...]
    }
  ],
  "summary": {
    "total_lines": 1,
    "lines_with_existing_barcode": 1,
    "lines_with_found_barcode": 1,
    "lines_matched": 1,
    "lines_not_found": 0,
    "lines_error": 0
  },
  "mode_used": "deepseek_judge",
  "query_word_used": "barkodu nedir"
}
```

---

### `GET /health` — Sistem Durumu

API durumunu ve yapılandırmasını kontrol eder.

```bash
curl http://localhost:9000/health
```

**Yanıt:**

```json
{
  "ok": true,
  "version": "0.1.0",
  "default_mode": "deepseek_judge",
  "search_provider": "serper",
  "llm_enabled": false
}
```

---

### `GET /modes` — Mevcut Modlar

Kullanılabilir arama modlarını ve yeteneklerini listeler.

```bash
curl http://localhost:9000/modes
```

**Yanıt:**

```json
{
  "modes": [
    {"id": "rule_based", "label": "Kural Tabanlı", "uses_search": true, "uses_llm": false},
    {"id": "deepseek_judge", "label": "DeepSeek Yargıç", "uses_search": true, "uses_llm": true},
    {"id": "qwen_judge", "label": "Qwen Yargıç", "uses_search": true, "uses_llm": true},
    {"id": "openrouter_web_search", "label": "OpenRouter Web Arama", "uses_search": true, "uses_llm": true},
    {"id": "qwen_web_search", "label": "Qwen Web Arama", "uses_search": true, "uses_llm": true}
  ]
}
```

---

### Hata Ayıklama Uç Noktaları

#### `POST /search/test` — Arama Sağlayıcı Testi

```bash
curl -X POST http://localhost:9000/search/test \
  -H "Content-Type: application/json" \
  -d '{"query": "Ülker Çokoprens barkodu nedir", "provider": "serper", "max_results": 5}'
```

#### `POST /debug/extract-barcodes` — Barkod Çıkarma

```bash
curl -X POST http://localhost:9000/debug/extract-barcodes \
  -H "Content-Type: application/json" \
  -d '{"text": "Ülker Çokoprens barkod: 8690504007807"}'
```

#### `POST /debug/score-candidates` — Aday Puanlama

```bash
curl -X POST http://localhost:9000/debug/score-candidates \
  -H "Content-Type: application/json" \
  -d '{
    "product_name": "Ülker Çokoprens",
    "search_results": [
      {"title": "Ülker Çokoprens 81g", "snippet": "Barkod: 8690504007807", "url": "https://example.com"}
    ]
  }'
```

---

## Prodüksiyon Kurulumu (VPS / Docker)

### Gereksinimler

- VPS'te Docker ve Docker Compose kurulu
- `apps/api/.env` dosyasında API anahtarlarınız yapılandırılmış

### Adım 1: Yapılandırma

```bash
cp apps/api/.env.example apps/api/.env
# apps/api/.env dosyasını düzenleyin ve gerçek API anahtarlarınızı ekleyin
```

Ayarlanması gereken anahtar değişkenler:
- `OPENROUTER_API_KEY` — OpenRouter modu için gerekli
- `DASHSCOPE_API_KEY` — Qwen modu için gerekli
- `DEEPSEEK_API_KEY` — DeepSeek yargıç modu için gerekli
- `SERPER_API_KEY` — DeepSeek ve kural tabanlı modlar için gerekli (harici arama sağlayıcısı)
- `CORS_ORIGINS` — Prodüksiyon için alan adınız (örn: `https://sirketiniz.com`)

### Adım 2: Kurulum

```bash
./run_prod.sh
```

Bu Docker Compose ile her iki servisi de derler ve başlatır:
- API: http://localhost:9000
- Web: http://localhost:3000

### Adım 3: Doğrulama

```bash
./run_prod.sh --check
```

### Adım 4: Ters Proxy (Önerilir)

Müşteriye yönelik demo için Nginx veya Traefik kullanın:

```nginx
server {
    listen 80;
    server_name sirketiniz.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
    }

    location /api/ {
        proxy_pass http://localhost:9000/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
    }
}
```

Aynı alan adında ters proxy kullanıyorsanız web derlemesi:

```bash
NEXT_PUBLIC_API_URL=https://sirketiniz.com/api docker compose up --build -d
```

### Durdurma

```bash
./run_prod.sh --down
```

---

## Ortam Değişkenleri

Tam liste için `apps/api/.env.example` dosyasına bakın. Ana değişkenler:

| Değişken | Açıklama | Varsayılan |
|----------|----------|------------|
| `DEFAULT_MODE` | Varsayılan arama modu | `deepseek_judge` |
| `QUERY_WORD` | Varsayılan sorgu kelimesi | `barkodu nedir` |
| `OPENROUTER_API_KEY` | OpenRouter API anahtarı | (boş) |
| `OPENROUTER_SEARCH_MODEL` | Web arama modeli | `qwen/qwen3.6-flash` |
| `OPENROUTER_JUDGE_MODEL` | Aday değerlendirme modeli | `deepseek/deepseek-v4-flash` |
| `DASHSCOPE_API_KEY` | Alibaba DashScope (Qwen) anahtarı | (boş) |
| `DEEPSEEK_API_KEY` | DeepSeek API anahtarı | (boş) |
| `SERPER_API_KEY` | Serper.dev arama anahtarı | (boş) |
| `CORS_ORIGINS` | İzin verilen CORS kökenleri | `*` |
| `ERP_MODE` | ERP modu: mock veya sql | `mock` |
| `SEARCH_PROVIDER` | Harici arama: mock/serper/google_cse/serpapi | `mock` |
| `SEARCH_LOCALE_GL` | Arama coğrafi konumu | `tr` |
| `SEARCH_LOCALE_HL` | Arama dili | `tr` |
| `MIN_CONFIDENCE` | Minimum eşleşme güveni | `0.85` |
| `ENABLE_SEARCH_CACHE` | Arama önbelleği | `true` |

---

## SQL ERP Entegrasyonu

Dahili ürün veritabanınızı bağlamak için:

```env
ERP_MODE="sql"
ERP_DATABASE_URL="postgresql+asyncpg://kullanici:sifre@host:5432/veritabani"
ERP_SQL_QUERY="SELECT product_name, barcode, erp_code, supplier_code FROM products WHERE lower(product_name)=lower(:product_name) LIMIT 1"
```

Sorgu `:product_name` parametresini kabul etmeli ve `barcode` ile `product_name` döndürmelidir.

---

## Lisans

MIT
