# NetSentinel: Otonom Ağ ve Sunucu Doktoru (SRE/NMS Bot) 🛡️🖥️

## Proje Özeti
Otel ve kurumsal şirket ağlarında yaşanabilecek "Gece yarısı sunucu/cihaz çökmesi" krizlerine, insan müdahalesine gerek kalmadan saniyeler içinde çözüm üreten asenkron bir **SRE (Site Reliability Engineering)** otomasyon betiğidir.

NetSentinel; ağdaki kritik cihazları (IPTV sunucuları, Hotspot Controller, Web Server) sürekli dinler. Sistemde bir "Timeout" algıladığında, arıza kaydı açmakla vakit kaybetmez; doğrudan çöken cihaza donanımsal **Wake-on-LAN (Magic Packet)** göndererek veya sunucuya **SSH** ile sızarak kilitlenen servisi yeniden başlatır ve yöneticinin Telegram adresine rapor sunar.

## Mimarinin Avantajları ve Sistem Yaklaşımı
* **Windows Ping Sendromu Koruması:** Standart ICMP ping paketlerinin Windows ortamında verdiği "Sahte Başarılı" sonuçlar (False Positive), raw socket output (TTL değerleri) okunarak aşılmış ve %100 doğruluk sağlanmıştır.
* **Asenkron Tarama Mimarisi:** `asyncio` ve `python-telegram-bot` kullanılarak, bot aynı anda hem ağı dinler hem de dışarıdan komut kabul edebilir (non-blocking).
* **Donanımsal Tetikleme:** Klasik "ping-pong" izleme yazılımlarının aksine, cihaz ağdan tamamen kopsa bile MAC adresi üzerinden OSI Katman-2 seviyesinde müdahale eder.

## Telegram Otonom Komut Merkezi
Sistem tamamen chat-ops mantığıyla çalışır. Herhangi bir web arayüzüne ihtiyaç duymadan cihazlar otonom radara eklenebilir.

* `➕ /ekle <isim> <ip> <mac>`: İzleme havuzuna cihaz ekler.
* `➖ /sil <isim>`: Cihazı izleme dışı bırakır.
* `📋 /liste`: Radardaki tüm sistemlerin anlık durumunu gösterir.

## Canlı Çalışma Logları (Telegram Raporu)
Aşağıda sistemin bir cihazın (sunucunun) ağdan düştüğünü saniyesinde tespit edip, donanımsal müdahale paketini (WoL) gönderdiği ve cihaz ağa döner dönmez operasyonu başarıyla kapattığı canlı ortam anı görülmektedir:

<img width="597" alt="sistem_baslatma" src="https://github.com/user-attachments/assets/1db7f52e-eda7-457b-8de5-6c010cbd454e" />

<img width="638" alt="sistem_kontrol" src="https://github.com/user-attachments/assets/cd3f5aae-8605-4d85-b60e-315d580f936e" />

