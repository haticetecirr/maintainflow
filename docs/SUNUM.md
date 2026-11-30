# MaintainFlow: Sunum Metni

Tahmini süre: 10-12 dakika (canlı demo dahil).
Sunumdan önce: `python manage.py runserver` çalışıyor olsun, tarayıcıda giriş sayfası açık olsun.
Demo verisini taze yüklemek için `db.sqlite3` dosyasını silip `migrate` ve `seed_demo` komutlarını çalıştırın.
Tüm demo hesapların şifresi `demo1234`.

---

## 1. Giriş ve problem (yaklaşık 1 dakika)

> Merhaba hocam, bizim konumuz 8 numaralı proje: **MaintainFlow, ekipman bakımı ve iş emirleri yönetimi.**
>
> Üretim yapan küçük bir fabrikayı ya da atölyeyi düşünelim. Bir makine arıza yaptığında üretim duruyor, müşteri siparişleri gecikiyor ve onarım maliyeti artıyor. Ödev metninde de belirtildiği gibi NIST'in araştırmaları yetersiz bakımı duruş süreleri ve hatalı ürünlerle ilişkilendiriyor.
>
> Bu tür atölyelerde arızalar genelde sözlü olarak, telefonla ya da kâğıda yazılarak bildiriliyor. Kimin hangi işle uğraştığı, bir makinenin daha önce kaç kez bozulduğu veya bakım tarihinin geçip geçmediği takip edilemiyor.
>
> MaintainFlow bu sorunu çözmek için geliştirdiğimiz bir web uygulaması. Arızaları kayıt altına alıyor, planlı bakımları düzenliyor ve her makinenin bakım geçmişini tek yerde topluyor.

## 2. Kullanıcılar ve kapsam (yaklaşık 1 dakika)

> Sistemde üç rol var ve her rolün yetkisi farklı:
>
> - **Operatör:** Makinenin başında çalışan kişi. Arızayı bildirir, üretime etkisini yazar ve fotoğraf ekleyebilir.
> - **Süpervizör:** Bakım sorumlusu. Gelen talebi inceler, öncelik verir, teknisyen atar, biten işi onaylar ya da gerekirse yeniden açar. Ekipman kayıtlarını da süpervizör yönetir.
> - **Teknisyen:** Kendisine atanan işi yapar. Muayene bulgularını, yaptığı işlemleri, kullandığı parçaları ve tamamlama notunu girer.
>
> Ödevdeki kapsama uygun olarak tek tesis, dört ekipman kategorisi (CNC tezgahları, kompresörler, konveyörler ve presler) ve elle girilen kayıtlarla çalışıyoruz.
>
> Teknoloji olarak Python, Django ve SQLite kullandık. Arayüz harici bir kütüphaneye ihtiyaç duymuyor, internet bağlantısı olmadan da çalışıyor.

## 3. Canlı demo (yaklaşık 6 dakika)

### 3.1 Gösterge paneli (süpervizör)

*`supervizor` ile giriş yapın.*

> İlk olarak süpervizör olarak giriş yapıyorum. Bu ekran herkesin ortak gösterge paneli.
>
> - En üstte kırmızı bir uyarı var: **CNC-01 arızalı.** Bu makinede üretimi durduran bir arıza açık.
> - Kartlarda açık iş emri, **gecikmiş iş**, arızalı makine ve **yeniden açılmış iş** sayılarını görüyoruz.
> - Ödevde istenen iki liste burada: **gecikmiş işler**, yani hedef tarihi geçmiş ama bitmemiş işler, ve **sık arıza yapan makineler**. Örneğin KNV-01 konveyörü son 90 günde 3 kez arıza yapmış. Yönetici bu listeye bakarak tekrarlayan sorunları araştırabilir.
> - Ayrıca **yarım kalan ve yeniden açılan işler**, **yaklaşan planlı bakımlar** ve makine durumlarının dağılımı da burada görünüyor.

### 3.2 Arıza bildirimi (operatör)

*Çıkış yapın, `operator1` ile giriş yapın. Sol menüden "Arıza bildir".*

> Şimdi operatör gözünden bakalım. Operatör sadece arıza bildirebiliyor ve kayıtları görebiliyor. Atama veya onay gibi yetkileri yok.
>
> Makine olarak örneğin **CNC-03**'ü seçiyorum, başlık ve açıklama yazıyorum. Üretime etkisi olarak **"Üretim durdu"** seçiyorum ve isterseniz bir fotoğraf ekliyorum.

*Bildirimi gönderin.*

> Bildirim oluştu ve durum **Açık**. Sağdaki bilgiler kısmına bakarsanız makine **hemen "Arızalı"** oldu. Bu, projenin ana zorluğuyla ilgili; birazdan açıklayacağım. Sağ altta durum geçmişinin ilk satırı oluştu: kim bildirdi, saat kaçta bildirdi.

### 3.3 İnceleme ve atama (süpervizör)

*`supervizor` ile giriş yapın. Sol menüdeki Bildirimler sayısını gösterin, yeni iş emrini açın.*

> Süpervizöre yeni arıza için bildirim geldi. İş emrini açıyorum. Sağ tarafta **"İncele ve ata"** paneli var. Öncelik olarak **Acil** seçip `teknisyen1`, yani Mehmet Kaya'yı atıyorum.
>
> Hedef tarihi boş bıraktığımda sistem önceliğe göre kendisi hesaplıyor: acil işler için 1 gün, yüksek için 3, orta için 7, düşük için 14 gün. Durum **Atandı** oldu ve geçmişe yeni bir satır eklendi.

### 3.4 Teknisyenin çalışması

*`teknisyen1` ile giriş yapın. Bildirimlerden işi açın.*

> Teknisyen olarak giriş yaptım. "Bana atanan işler" listesinde bu iş görünüyor. **Çalışmaya başla** diyorum ve durum **Devam ediyor** oluyor.
>
> Şimdi teknisyen raporunu dolduruyorum: muayene bulguları, yapılan işlemler ve tamamlama notu. Aşağıdan kullanılan parçayı ekliyorum, örneğin "Rulman 6205" ve 2 adet.
>
> Üç alanı boş bırakıp tamamlamaya çalışırsam sistem izin vermiyor. Kayıtların eksiksiz olması için bu kontrolü bilinçli olarak koyduk. Alanları doldurup **İşi tamamla** diyorum. Durum **Tamamlandı** oldu ve makine tekrar **Çalışıyor** görünüyor.

### 3.5 Onay, yeniden açma ve durum geçmişi

*`supervizor` ile giriş yapın. Demo verisindeki KMP-01 "Kompresör sık sık duruyor" iş emrini açın.*

> Süpervizör tamamlanan işi **Onayla ve kapat** ile kapatabilir. Arıza tekrarlarsa gerekçe yazarak **yeniden açabilir**. Gerekçesiz yeniden açma yapılamıyor.
>
> Örnek olarak demo verisindeki bu kompresör işine bakalım. Sağdaki **durum geçmişinde** işin bütün hikâyesi var: kim bildirdi, kim atadı, teknisyen ne zaman başladı ve bitirdi, süpervizör ne zaman kapattı. Sonra arıza tekrarlayınca iş **"Arıza tekrarladı"** gerekçesiyle yeniden açılmış ve başka bir teknisyene devredilmiş.
>
> Bu geçmiş kayıtları **değiştirilemez ve silinemez.** Bu kural sadece arayüzde değil, veri modeli seviyesinde de uygulanıyor. Böylece yarım kalan veya yeniden açılan işler her zaman görünür.

### 3.6 Ekipman kaydı ve planlı bakım

*Sol menüden "Ekipmanlar", ardından KNV-01'i açın.*

> Ekipman kaydında makine kodu, kategori, konum, bakım aralığı, son ve sonraki bakım tarihi var. Makine detayında açık işler ve **geçmiş onarımlar** yapılan işlemler ve kullanılan parçalarla birlikte listeleniyor.
>
> Planlı bakım tarafında ise bakım tarihine 7 gün kalan veya tarihi geçmiş her makine için sistem otomatik olarak **Planlı bakım** iş emri açıyor ve süpervizöre hatırlatma gönderiyor. İş emirleri listesinde "Planlı bakım" türündeki kayıtlar bu şekilde oluştu.
>
> Bu kontrol gösterge paneli her açıldığında yapılıyor. Ayrıca sunucuda günlük çalışacak bir komut da var: `generate_maintenance`. Aynı makine için bitmemiş bir bakım varsa ikinci bir görev açılmıyor. Planlı bakım tamamlanınca sonraki bakım tarihi bakım aralığına göre otomatik ileri alınıyor.

## 4. Ana zorluk ve çözümümüz (yaklaşık 1,5 dakika)

> Ödevde belirtilen ana zorluk şu: **öncelikler değiştiğinde acil onarımları, planlı bakımları ve makinenin kullanılabilirliğini tutarlı tutmak.**
>
> Bunu çözmek için makine durumunu **kimsenin elle seçmesine izin vermedik.** Makine durumu her işlemden sonra, o makinenin bitmemiş iş emirlerine bakılarak yeniden hesaplanıyor:
>
> 1. Üretimi durduran ya da önceliği **acil** olan bitmemiş bir onarım varsa makine **Arızalı** oluyor.
> 2. Böyle bir iş yoksa ama üzerinde çalışılan bir iş varsa makine **Bakımda** oluyor.
> 3. Hiçbiri yoksa makine **Çalışıyor** görünüyor.
>
> Bu yöntemin sonuçları şunlar:
> - Süpervizör bir işin önceliğini **acile** çekerse makine hemen arızalı görünüyor, önceliği düşürürse tekrar çalışır görünüyor. Bu sırada hedef tarih de yeni önceliğe göre güncelleniyor.
> - Planlı bakım sürerken acil bir arıza gelirse **acil durum öncelikli** oluyor ve makine arızalı görünüyor.
> - Kapatılmış acil bir iş yeniden açılırsa makine yine arızalı oluyor.
>
> Ayrıca tüm durum değişiklikleri tek bir modülden geçiyor. Bu modül izin verilen geçişler tablosunu kontrol ediyor. Örneğin bir iş başlamadan tamamlanamıyor ve atanmadan kapatılamıyor. Aynı anda iki kişi işlem yaparsa veritabanında kayıt kilitleniyor, böylece veri bozulmuyor.

## 5. Testler (yaklaşık 30 saniye)

> Uygulamanın kurallarını otomatik testlerle doğruladık. `python manage.py test maintenance` komutu **27 testi** çalıştırıyor ve hepsi geçiyor.
>
> Testlerde şunlar kontrol ediliyor: tam iş akışı, geçersiz geçişlerin engellenmesi, rol yetkileri, geçmişin değiştirilemezliği, öncelik değişince makine durumunun ve hedef tarihin güncellenmesi, planlı bakımla acil arızanın çakışması, planlı bakımın tekrar açılmaması, fotoğraf yükleme ve ekranlar.

## 6. Kapanış (yaklaşık 30 saniye)

> Özetlersek MaintainFlow ödevde istenen bütün maddeleri karşılıyor: üç rol, ekipman kaydı, fotoğraflı arıza bildirimi, net durumlarla iş emri takibi, teknisyen raporu, otomatik planlı bakım, gecikmiş işleri ve sık arıza yapan makineleri gösteren gösterge paneli ve değiştirilemez durum geçmişi.
>
> Bu sayede bakım ekibi daha iyi koordine oluyor ve yöneticiler tekrarlayan arızaları inceleyip gelecekteki bakımları planlayabileceği güvenilir bir geçmişe sahip oluyor.
>
> Proje ileride birden fazla tesise, yedek parça stok takibine veya e-posta bildirimlerine genişletilebilir.
>
> Dinlediğiniz için teşekkür ederiz. Sorularınızı alabiliriz.

---

## Olası sorular için kısa cevaplar

- **Makine durumunu neden elle değiştiremiyoruz?** Elle değiştirilebilseydi iş emirleriyle çelişebilirdi. Örneğin acil arızası açık bir makine "çalışıyor" görünebilirdi. Durumu iş emirlerinden hesaplamak bu çelişkiyi baştan önlüyor.
- **Geçmiş kayıtları gerçekten değiştirilemiyor mu?** Evet. Kayıt oluşturulduktan sonra güncelleme ve silme işlemleri model seviyesinde hata veriyor. Yönetim panelinde de iş emirleri salt okunur.
- **Planlı bakım neden iki kez açılmıyor?** Aynı makine için bitmemiş bir planlı bakım varsa sistem yenisini oluşturmuyor. Bu yüzden komut günde kaç kez çalışırsa çalışsın sonuç değişmiyor.
- **Sık arıza ölçütü nedir?** Son 90 günde en az 2 arıza onarımı. Bu değerler ayarlar dosyasından değiştirilebiliyor.
- **Operatör yetkisi olmayan bir işlemi denerse ne olur?** Arayüzde ilgili buton görünmüyor. Doğrudan adrese istek gönderse bile sunucu "yetkiniz yok" (403) yanıtı veriyor. Bunu testlerle de doğruladık.
- **Hedef tarih nasıl belirleniyor?** Önceliğe göre: acil 1 gün, yüksek 3 gün, orta 7 gün, düşük 14 gün. Süpervizör isterse elle de girebiliyor. Planlı bakımda hedef tarih, bakım tarihi oluyor.
