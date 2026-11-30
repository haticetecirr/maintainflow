"""Demo verisi: her rolden kullanıcılar, ekipmanlar ve gerçekçi iş emri geçmişi.

Tüm iş emirleri services.py üzerinden, geçmiş tarihlerde oluşturulur; böylece
durum geçmişi, makine durumları ve bildirimler gerçek kullanımdaki gibi tutarlıdır.
"""
from contextlib import contextmanager
from datetime import datetime, time, timedelta
from unittest import mock

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from maintenance import services
from maintenance.models import Category, Equipment, Notification, User, WorkOrder

PASSWORD = "demo1234"
P = WorkOrder.Priority
I = WorkOrder.Impact


class Command(BaseCommand):
    help = "Boş veritabanına demo kullanıcıları, ekipmanları ve iş emirlerini yükler."

    def handle(self, *args, **options):
        if User.objects.exists():
            raise CommandError("Veritabanı boş değil. Sıfırlamak için db.sqlite3 dosyasını silip migrate çalıştırın.")
        self.today = timezone.localdate()
        with transaction.atomic():
            self.create_users()
            self.create_equipment()
            self.create_work_orders()
        self.stdout.write(self.style.SUCCESS(f"Demo verisi yüklendi. Tüm demo hesapların şifresi: {PASSWORD}"))

    # ------------------------------------------------------------------ #
    @contextmanager
    def at(self, days_ago, hour=9, minute=0):
        """Bu blok içindeki işlemleri geçmişteki bir anda yapılmış gibi kaydeder."""
        moment = timezone.make_aware(
            datetime.combine(self.today - timedelta(days=days_ago), time(hour, minute))
        )
        with mock.patch("django.utils.timezone.now", return_value=moment):
            yield

    def create_users(self):
        def make(username, first, last, role, **extra):
            return User.objects.create_user(
                username, password=PASSWORD, first_name=first, last_name=last, role=role, **extra
            )

        R = User.Role
        self.sup = make("supervizor", "Ayşe", "Yılmaz", R.SUPERVISOR, is_staff=True, is_superuser=True)
        self.tech1 = make("teknisyen1", "Mehmet", "Kaya", R.TECHNICIAN)
        self.tech2 = make("teknisyen2", "Emre", "Demir", R.TECHNICIAN)
        self.op1 = make("operator1", "Zeynep", "Arslan", R.OPERATOR)
        self.op2 = make("operator2", "Can", "Öztürk", R.OPERATOR)

    def create_equipment(self):
        cats = {n: Category.objects.create(name=n) for n in
                ["CNC tezgahları", "Kompresörler", "Konveyörler", "Presler"]}
        rows = [
            # kod, ad, kategori, konum, aralık, son bakımdan bu yana geçen gün
            ("CNC-01", "CNC Torna Tezgahı", "CNC tezgahları", "Üretim Holü A", 90, 40),
            ("CNC-02", "CNC Dik İşleme Merkezi", "CNC tezgahları", "Üretim Holü A", 90, 86),
            ("CNC-03", "CNC Freze", "CNC tezgahları", "Üretim Holü B", 120, 20),
            ("KMP-01", "Vidalı Hava Kompresörü", "Kompresörler", "Kompresör Odası", 60, 30),
            ("KMP-02", "Yedek Hava Kompresörü", "Kompresörler", "Kompresör Odası", 60, 63),
            ("KNV-01", "Montaj Hattı Konveyörü", "Konveyörler", "Montaj Hattı", 30, 10),
            ("KNV-02", "Paketleme Konveyörü", "Konveyörler", "Paketleme Alanı", 30, 26),
            ("PRS-01", "Hidrolik Pres 200 t", "Presler", "Pres Atölyesi", 45, 15),
            ("PRS-02", "Eksantrik Pres", "Presler", "Pres Atölyesi", 45, 50),
        ]
        self.eq = {}
        for code, name, cat, loc, interval, since in rows:
            last = self.today - timedelta(days=since)
            self.eq[code] = Equipment.objects.create(
                code=code, name=name, category=cats[cat], location=loc,
                service_interval_days=interval, last_service_date=last,
            )

    def _closed_repair(self, code, days_ago, title, desc, impact, prio, tech, findings, actions, parts):
        with self.at(days_ago, 8, 20):
            wo = services.report_fault(self.op1, self.eq[code], title, desc, impact)
        with self.at(days_ago, 8, 45):
            services.assign(self.sup, wo, tech, prio)
        with self.at(days_ago, 9, 30):
            services.start_work(tech, wo)
            for name, qty in parts:
                services.add_part(tech, wo, name, qty)
        with self.at(days_ago, 14, 10):
            services.complete(tech, wo, findings, actions, "Makine test edildi, üretime teslim edildi.")
        with self.at(days_ago, 16, 0):
            services.close(self.sup, wo, "Kontrol edildi, onaylandı.")
        return wo

    def create_work_orders(self):
        # --- Geçmiş onarımlar (ekipman geçmişi ve tekrarlayan arızalar için) ---
        self._closed_repair(
            "KNV-01", 75, "Bant kayıyor", "Konveyör bandı sağa kayıyor, ürünler düşüyor.",
            I.REDUCED, P.HIGH, self.tech1, "Bant gerginliği düşük, ayar cıvatası gevşemiş.",
            "Bant gerginliği ayarlandı, cıvata sabitlendi.", [],
        )
        self._closed_repair(
            "KNV-01", 41, "Tahrik motoru aşırı ısınıyor", "Motor gövdesi çok sıcak, yanık kokusu var.",
            I.STOPPED, P.URGENT, self.tech2, "Motor rulmanı dağılmış, sargılar sağlam.",
            "Rulmanlar değiştirildi, yağlama yapıldı.", [("Rulman 6205-2RS", 2), ("Gres yağı 400 g", 1)],
        )
        self._closed_repair(
            "PRS-02", 55, "Hidrolik yağ kaçağı", "Silindir altından yağ damlıyor.",
            I.REDUCED, P.HIGH, self.tech1, "Silindir keçesi yırtılmış.",
            "Keçe takımı değiştirildi, yağ seviyesi tamamlandı.", [("Silindir keçe takımı", 1), ("Hidrolik yağ 46 (lt)", 8)],
        )
        self._closed_repair(
            "KMP-01", 38, "Basınç düşüyor", "Hat basıncı 6 bar'ın altına iniyor.",
            I.REDUCED, P.HIGH, self.tech2, "Emiş filtresi tıkalı.",
            "Hava filtresi değiştirildi.", [("Hava emiş filtresi", 1)],
        )

        # --- KMP-01: tamamlandı, kapandı, arıza tekrarlayınca yeniden açıldı ---
        with self.at(21, 10, 15):
            kmp = services.report_fault(self.op2, self.eq["KMP-01"], "Kompresör sık sık duruyor",
                                        "Yük altında termik atıyor, 10-15 dakikada bir duruyor.", I.REDUCED)
        with self.at(21, 11):
            services.assign(self.sup, kmp, self.tech2, P.HIGH)
        with self.at(20, 9):
            services.start_work(self.tech2, kmp)
            services.add_part(self.tech2, kmp, "Termik röle 16-20 A", 1)
        with self.at(20, 15):
            services.complete(self.tech2, kmp, "Termik röle ayarı düşük, kontaktör uçları oksitli.",
                              "Termik röle değiştirildi, kontaktör uçları temizlendi.", "2 saat yük altında test edildi.")
        with self.at(19, 9):
            services.close(self.sup, kmp)
        with self.at(5, 8, 40):
            services.reopen(self.sup, kmp, "Arıza tekrarladı: kompresör yine termik atıyor.")
        with self.at(5, 9):
            services.assign(self.sup, kmp, self.tech1, P.HIGH, note="Kök neden analizi için Mehmet'e devredildi.")
        with self.at(4, 10):
            services.start_work(self.tech1, kmp)
        with self.at(4, 16):
            services.save_report(self.tech1, kmp, "Soğutucu fan kanatlarında kırık var, yağ soğutucu kirli.",
                                 "Yağ soğutucu temizlendi. Fan kanadı siparişi bekleniyor.", "")

        # --- CNC-01: üretimi durduran acil arıza, devam ediyor ve gecikmiş ---
        with self.at(2, 7, 50):
            cnc = services.report_fault(self.op1, self.eq["CNC-01"], "Mil motoru çalışmıyor",
                                        "Sabah vardiyasında mil motoru 'Spindle Alarm 751' verdi, tezgah durdu.", I.STOPPED)
        with self.at(2, 8, 5):
            services.assign(self.sup, cnc, self.tech1, P.URGENT)
        with self.at(2, 8, 30):
            services.start_work(self.tech1, cnc)
            services.add_part(self.tech1, cnc, "Enkoder kablosu", 1)

        # --- PRS-01: tamamlandı, süpervizör onayı bekliyor ---
        with self.at(1, 13):
            prs = services.report_fault(self.op2, self.eq["PRS-01"], "Emniyet bariyeri arıza veriyor",
                                        "Işık bariyeri ara ara kesiliyor, pres güvenlik nedeniyle duruyor.", I.STOPPED)
        with self.at(1, 13, 20):
            services.assign(self.sup, prs, self.tech2, P.URGENT)
        with self.at(1, 13, 45):
            services.start_work(self.tech2, prs)
        with self.at(1, 15, 30):
            services.complete(self.tech2, prs, "Alıcı ünite lensi yağ buharı ile kirlenmiş, konnektör gevşek.",
                              "Lens temizlendi, konnektör sıkıldı, bariyer testi yapıldı.", "Bariyer 20 çevrim test edildi, sorun yok.")

        # --- CNC-02: atanmış ama başlanmamış, hedef tarihi geçmiş ---
        with self.at(10, 11):
            cnc2 = services.report_fault(self.op1, self.eq["CNC-02"], "Soğutma sıvısı pompası zayıf",
                                         "Takım ucuna yeterli soğutma sıvısı gelmiyor.", I.REDUCED)
        with self.at(9, 9):
            services.assign(self.sup, cnc2, self.tech2, P.MEDIUM)

        # --- KNV-01: üçüncü arıza, atanmış ---
        with self.at(3, 14):
            knv = services.report_fault(self.op2, self.eq["KNV-01"], "Bant yine kayıyor",
                                        "Montaj hattında bant sola kayıyor.", I.REDUCED)
        with self.at(3, 14, 30):
            services.assign(self.sup, knv, self.tech1, P.HIGH)

        # --- KNV-02: yeni bildirim, süpervizör incelemesi bekliyor (fotoğrafsız) ---
        with self.at(0, 9, 15):
            services.report_fault(self.op1, self.eq["KNV-02"], "Sensör ürünü algılamıyor",
                                  "Paketleme girişindeki fotosel bazı kutuları algılamıyor.", I.REDUCED)

        # --- Planlı bakımlar: tarihi gelen makineler için görevler + hatırlatmalar ---
        with self.at(6, 6):
            services.generate_due_maintenance()
        pm = WorkOrder.objects.get(equipment=self.eq["KMP-02"], kind=WorkOrder.Kind.PREVENTIVE)
        with self.at(1, 9):
            services.assign(self.sup, pm, self.tech2, P.MEDIUM)
        with self.at(0, 8, 30):
            services.start_work(self.tech2, pm)
        services.generate_due_maintenance()

        # Eski bildirimler okunmuş sayılsın
        Notification.objects.filter(created_at__lt=timezone.now() - timedelta(days=2)).update(is_read=True)
