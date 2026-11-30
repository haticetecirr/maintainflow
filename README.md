# MaintainFlow: Ekipman Bakımı ve İş Emirleri

Küçük bir fabrika veya atölye için bakım yönetim sistemi. Operatörler arızaları bildirir,
süpervizörler önceliklendirip teknisyen atar, teknisyenler yaptıkları işi kaydeder. Planlı
bakımlar zamanı gelince otomatik oluşturulur ve gösterge paneli gecikmiş işleri ve sık arıza
yapan makineleri gösterir.

![Gösterge paneli](docs/ekran/gosterge-paneli.png)

## İçindekiler

1. [Ödev gereksinimleri ve karşılıkları](#ödev-gereksinimleri-ve-karşılıkları)
2. [Kurulum ve çalıştırma](#kurulum-ve-çalıştırma)
3. [Demo hesaplar](#demo-hesaplar)
4. [Kullanım senaryosu](#kullanım-senaryosu)
5. [İş kuralları](#iş-kuralları)
6. [Planlı bakımın otomatik çalıştırılması](#planlı-bakımın-otomatik-çalıştırılması)
7. [Testler](#testler)
8. [Proje yapısı](#proje-yapısı)

## Ödev gereksinimleri ve karşılıkları

| Ödevdeki gereksinim | Uygulamadaki karşılığı |
|---|---|
| Kullanıcılar: operatör, teknisyen, süpervizör | Kullanıcı modelinde `role` alanı. Her ekran ve her işlem rol kontrolü yapar (`views.py`, `services.py`). |
| Ekipman kaydı: makine kodu, konum, bakım aralığı, geçmiş onarımlar | **Ekipmanlar** ekranı. Makine detayında açık işler ve parçalarıyla birlikte onarım/bakım geçmişi. |
| Operatör arıza bildirir, üretime etkisini yazar, fotoğraf ekler | **Arıza bildir** formu: üretime etki (etkisi yok / yavaşladı / durdu) ve fotoğraf yükleme. |
| Süpervizör inceler, öncelik verir, teknisyen atar, takip eder | İş emri detayında **İncele ve ata**, **Önceliği değiştir**, **Onayla ve kapat**, **Yeniden aç** panelleri. |
| Net durumlar | Açık → Atandı → Devam ediyor → Tamamlandı → Kapatıldı, gerekirse Yeniden açıldı. Geçersiz geçişler engellenir. |
| Teknisyen bulguları, yapılan işlemleri, parçaları ve tamamlama notunu kaydeder | Teknisyen raporu formu (taslak kaydetme ve tamamlama) ve kullanılan parçalar tablosu. |
| Planlı bakım tarihleri hatırlatma ve bakım görevi üretir | `generate_maintenance` komutu ve gösterge paneli açılışı. Görev oluşturur, süpervizörlere bildirim gönderir. |
| Ortak dashboard: gecikmiş işler ve tekrarlayan sorunlu ekipman | **Gösterge paneli**: gecikmiş işler, yarım kalan/yeniden açılan işler, sık arıza yapan makineler, yaklaşan bakımlar, durum grafikleri. |
| Her durum değişikliği kişi ve zaman bilgisiyle saklanır | `StatusChange` tablosu. Kayıtlar değiştirilemez ve silinemez. İş emri sayfasında zaman çizelgesi olarak görünür. |
| Yarım kalan ve yeniden açılan işler görünür | Panelde ayrı liste ve sayaç, iş emirlerinde "N× yeniden açıldı" etiketi. |
| Kapsam: tek tesis, az sayıda kategori, elle girilen kayıtlar | Tek tesis, 4 kategori, tüm veriler formlardan girilir. |
| Ana zorluk: acil onarım, planlı bakım ve makine kullanılabilirliği tutarlı kalmalı | Makine durumu elle değiştirilmez, açık iş emirlerinden her işlemde yeniden hesaplanır (ayrıntılar aşağıda). |

## Kurulum ve çalıştırma

Gereksinim: **Python 3.10 veya üzeri**.

```bash
git clone https://github.com/haticetecirr/maintainflow.git
cd maintainflow

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo        # demo kullanıcıları ve örnek veriler
python manage.py runserver
```

Tarayıcıda <http://127.0.0.1:8000> adresini açın.

Veritabanını sıfırlamak için `db.sqlite3` dosyasını silip `migrate` ve `seed_demo` komutlarını
yeniden çalıştırın.

## Demo hesaplar

Tüm demo hesapların şifresi: **`demo1234`**

| Kullanıcı adı | Ad | Rol |
|---|---|---|
| `supervizor` | Ayşe Yılmaz | Süpervizör (yönetim paneline `/admin` de girebilir) |
| `teknisyen1` | Mehmet Kaya | Teknisyen |
| `teknisyen2` | Emre Demir | Teknisyen |
| `operator1` | Zeynep Arslan | Operatör |
| `operator2` | Can Öztürk | Operatör |

Demo verisinde 9 makine ve şu durumlar hazır gelir: üretimi durduran acil bir arıza (CNC-01
"Arızalı"), yeniden açılmış bir iş (KMP-01), onay bekleyen tamamlanmış bir iş (PRS-01),
inceleme bekleyen yeni bir bildirim (KNV-02), gecikmiş işler, sık arıza yapan makineler ve
otomatik oluşturulmuş planlı bakımlar.

## Kullanım senaryosu

Uygulamayı tanıtırken şu akış en iyi sonucu verir:

1. **Operatör** (`operator1`) olarak giriş yapın. **Arıza bildir** ile bir makine seçin, üretime
   etkisini "Üretim durdu" seçin ve isterseniz fotoğraf ekleyin. Makine hemen **Arızalı** olur.
2. **Süpervizör** (`supervizor`) olarak giriş yapın. Panelde "İnceleme bekleyenler" listesinde
   bildirimi açın, öncelik verin ve bir teknisyen atayın. Hedef tarih önceliğe göre hesaplanır.
3. **Teknisyen** olarak giriş yapın. **Bildirimler** ekranında atamayı görün, işi açıp
   **Çalışmaya başla** deyin. Bulguları, yapılan işlemleri ve kullanılan parçaları girip
   **İşi tamamla** deyin. Makine yeniden **Çalışıyor** olur.
4. **Süpervizör** işi **Onayla ve kapat** ile kapatır. Arıza tekrarlarsa gerekçe yazarak
   **Yeniden aç** der. İş tekrar atanır ve makine yeniden arızalı görünür.
5. İş emrinin sağındaki **Durum geçmişi** her adımı kişi ve saatle gösterir.

| Arıza bildirimi | Teknisyen ekranı | Süpervizör onayı |
|---|---|---|
| ![](docs/ekran/ariza-bildir.png) | ![](docs/ekran/teknisyen-is-emri.png) | ![](docs/ekran/supervizor-onay.png) |

## İş kuralları

Tüm kurallar `maintenance/services.py` dosyasındadır. Ekranlar durumu doğrudan değiştirmez,
her zaman bu fonksiyonları çağırır.

### Durum geçişleri

```
            ┌──────────── (gerekçeyle reddet) ─────────────┐
            │                                              ▼
 Açık ──► Atandı ──► Devam ediyor ──► Tamamlandı ──► Kapatıldı
            ▲  ▲          │                │              │
            │  └─(devret)─┘                ▼              │
            └──────────────────────── Yeniden açıldı ◄────┘
```

| İşlem | Kim yapabilir | Koşul |
|---|---|---|
| Arıza bildir | Operatör, süpervizör | |
| Ata / yeniden ata / devret | Süpervizör | Yalnızca aktif bir teknisyene. Öncelik zorunlu. |
| Önceliği değiştir | Süpervizör | Bitmemiş işlerde. Hedef tarih yeniden hesaplanır. |
| Çalışmaya başla | Yalnızca atanan teknisyen | Durum "Atandı" olmalı. |
| Parça ekle, rapor taslağı | Yalnızca atanan teknisyen | Durum "Devam ediyor" olmalı. |
| Tamamla | Yalnızca atanan teknisyen | Bulgular, yapılan işlemler ve tamamlama notu dolu olmalı. |
| Kapat | Süpervizör | Tamamlanmış işler. Açık bildirim ancak gerekçe yazılarak (ör. mükerrer) kapatılır. |
| Yeniden aç | Süpervizör | Tamamlanmış veya kapatılmış işler, gerekçe zorunlu. |

Hedef tarih önceliğe göre belirlenir: Acil 1 gün, Yüksek 3 gün, Orta 7 gün, Düşük 14 gün.
Yeniden açılan işte süre yeniden açılma gününden başlar. Planlı bakımda hedef tarih bakım
tarihidir.

### Makine durumunun tutarlılığı

Makine durumu bir kullanıcı tarafından seçilmez. Her iş emri işleminden sonra makinenin bitmemiş
iş emirlerine bakılarak yeniden hesaplanır:

1. Üretimi durduran **veya** önceliği "Acil" olan bitmemiş bir arıza onarımı varsa: **Arızalı**
2. Değilse, üzerinde çalışılan (Devam ediyor) herhangi bir iş varsa: **Bakımda**
3. Hiçbiri yoksa: **Çalışıyor**

Bu sayede öncelikler değiştiğinde de tutarlılık korunur. Örneğin bir işin önceliği "Acil" yapılınca
makine hemen Arızalı görünür, önceliği düşürülünce tekrar çalışır görünür. Planlı bakım sürerken
acil bir arıza açılırsa acil durum önceliklidir ve makine Arızalı görünür. Yeniden açılan acil bir
onarım makineyi tekrar Arızalı yapar.

Eşzamanlı güncellemelerde iş emri satırı kilitlenir (`select_for_update`) ve her işlem tek bir
veritabanı işlemi (transaction) içinde yapılır.

### Planlı bakım

Bakım tarihine 7 gün veya daha az kalan (ya da tarihi geçmiş) her makine için bir **Planlı bakım**
iş emri açılır ve süpervizörlere hatırlatma bildirimi gider. Aynı makine için bitmemiş bir planlı
bakım varsa yenisi açılmaz, bu yüzden işlem istenildiği kadar tekrar çalıştırılabilir. Planlı bakım
tamamlandığında makinenin son bakım tarihi bugün, sonraki bakım tarihi bugün + bakım aralığı olur.

Ayarlar `config/settings.py` içindedir: `MAINTENANCE_REMINDER_DAYS` (7),
`REPEATED_FAILURE_WINDOW_DAYS` (90), `REPEATED_FAILURE_THRESHOLD` (2), `MAX_PHOTO_MB` (5).

## Planlı bakımın otomatik çalıştırılması

Gösterge paneli her açıldığında kontrol otomatik yapılır. Sunucu ortamında günlük çalıştırmak için:

```bash
python manage.py generate_maintenance
```

- Linux/macOS (cron, her gün 06:00): `0 6 * * * cd /yol/maintainflow && .venv/bin/python manage.py generate_maintenance`
- Windows: Görev Zamanlayıcı'da aynı komutu günlük görev olarak ekleyin.

## Testler

```bash
python manage.py test maintenance
```

27 test şunları doğrular: tam iş akışı ve geçmiş kaydı, geçersiz geçişlerin engellenmesi, rol
yetkileri, tamamlama için zorunlu alanlar, yeniden açma kuralları, geçmişin değiştirilemezliği,
makine durumu tutarlılığı (öncelik değişimi, planlı bakım ile acil onarım çakışması), planlı bakım
üretimi ve tekrar çalıştırılabilirliği, gösterge paneli sorguları, ekranlar, fotoğraf yükleme ve
demo verisi.

## Proje yapısı

```
config/                  Django ayarları ve ana URL'ler
maintenance/
  models.py              Kullanıcı, Kategori, Ekipman, İş emri, Parça, Durum geçmişi, Bildirim
  services.py            Tüm iş kuralları (geçişler, makine durumu, planlı bakım, panel sorguları)
  views.py / urls.py     Rol kontrollü ekranlar
  forms.py               Formlar ve doğrulamalar
  admin.py               Yönetim paneli (iş emirleri salt okunur)
  management/commands/   generate_maintenance, seed_demo
  templates/, static/    Arayüz (harici kütüphane gerektirmez, internetsiz çalışır)
  tests.py               Testler
docs/ekran/              Ekran görüntüleri
docs/SUNUM.md            Sunum metni ve demo akışı
```

Teknolojiler: Python, Django 5.1, SQLite, Pillow (fotoğraf yükleme için).

Not: Varsayılan ayarlar yerel geliştirme içindir. Gerçek bir sunucuda `DJANGO_SECRET_KEY`,
`DJANGO_DEBUG=0` ve `DJANGO_ALLOWED_HOSTS` ortam değişkenlerini ayarlayın.
