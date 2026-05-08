import os
import json
import asyncio
import platform
import socket
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Çevresel değişkenleri yükle
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
DB_FILE = "devices.json"

# Cihazların anlık durumunu aklında tutar ki her 10 saniyede bir "çöktü" diye spam yapmasın.
# Örn: {"Oda_5_Wifi": "ONLINE"}
status_memory = {}


def load_devices():
    """ Kayıtlı cihazları JSON dosyasından okur """
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r") as f:
        return json.load(f)


def save_devices(data):
    """ Yeni eklenen/silinen cihazları JSON'a kaydeder """
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)


async def ping_device(ip):
    """ Asenkron ping atar ve Windows'un sahte başarılı sonuçlarını (Yalanlarını) engeller """
    param = '-n' if platform.system().lower() == 'windows' else '-c'

    # Çıktıyı doğrudan okumak için komutu yakalıyoruz
    process = await asyncio.create_subprocess_shell(
        f"ping {param} 1 {ip}",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await process.communicate()

    # Çıktıyı metne çevirip küçültüyoruz
    output = stdout.decode(errors='ignore').lower()

    # Gerçek bir ping başarısında kesinlikle "ttl=" ibaresi bulunur. Yoksa cihaz ölüdür.
    if "ttl=" in output:
        return True
    return False


async def wake_on_lan(mac):
    """
    Çöken cihaza MAC adresi üzerinden 'Sihirli Paket (Magic Packet)' gönderir.
    Eğer cihazın BIOS'unda Wake-on-LAN açıksa, cihaz kapalı olsa bile uyanır.
    """
    try:
        # MAC adresini temizle (AA:BB:CC veya AA-BB-CC formatlarını destekler)
        mac_hex = mac.replace(':', '').replace('-', '')
        if len(mac_hex) != 12:
            return False

        # Sihirli Paket: 6 adet FF ve ardından 16 kere MAC adresi
        data = bytes.fromhex('FF' * 6 + mac_hex * 16)
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(data, ('<broadcast>', 9))
        sock.close()
        return True
    except Exception as e:
        print(f"WoL Hatası: {e}")
        return False


async def monitor_loop(context: ContextTypes.DEFAULT_TYPE):
    """ Arka planda durmaksızın çalışan kalp: Her 10 saniyede bir tarar """
    devices = load_devices()

    for name, info in devices.items():
        ip = info.get("ip")
        mac = info.get("mac")

        is_alive = await ping_device(ip)
        current_state = "ONLINE" if is_alive else "OFFLINE"

        # Eğer durum değiştiyse (Cihaz düştüyse veya geri geldiyse raporla)
        if status_memory.get(name) != current_state:
            status_memory[name] = current_state

            if current_state == "OFFLINE":
                mesaj = (
                    f"🚨 **DİKKAT KESİNTİ!**\n\n"
                    f"🖥️ **Cihaz:** `{name}`\n"
                    f"🌐 **IP:** `{ip}`\n\n"
                    f"🛠️ _MAC adresi ({mac}) üzerinden Wake-on-LAN donanımsal tetikleme gönderiliyor..._"
                )
                await context.bot.send_message(chat_id=CHAT_ID, text=mesaj, parse_mode="Markdown")
                await wake_on_lan(mac)  # Cihazı donanımsal olarak uyandırmayı dene
            else:
                await context.bot.send_message(
                    chat_id=CHAT_ID,
                    text=f"✅ **SİSTEM AKTİF:** `{name}` ({ip}) tekrar ağa katıldı.",
                    parse_mode="Markdown"
                )


# ================= TELEGRAM KOMUTLARI =================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🦅 NetSentinel V2 Aktif.\n\n"
        "Komutlar:\n"
        "➕ /ekle <isim> <ip> <mac>\n"
        "➖ /sil <isim>\n"
        "📋 /liste\n\n"
        "Sistem her 10 saniyede bir veritabanındaki tüm cihazları otonom tarayacaktır."
    )


async def add_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if len(args) != 3:
        await update.message.reply_text("❌ Kullanım hatası!\nFormat: `/ekle Ana_Sunucu 192.168.1.50 AA:BB:CC:DD:EE:FF`",
                                        parse_mode="Markdown")
        return

    name, ip, mac = args
    devices = load_devices()
    devices[name] = {"ip": ip, "mac": mac}
    save_devices(devices)

    status_memory[name] = "ONLINE"  # Eklenir eklenmez patlamasın diye
    await update.message.reply_text(f"✅ Otonom Radara Eklendi:\n\nAd: {name}\nIP: {ip}\nMAC: {mac}")


async def remove_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if len(args) != 1:
        await update.message.reply_text("❌ Kullanım hatası!\nFormat: `/sil Ana_Sunucu`", parse_mode="Markdown")
        return

    name = args[0]
    devices = load_devices()
    if name in devices:
        del devices[name]
        save_devices(devices)
        if name in status_memory: del status_memory[name]
        await update.message.reply_text(f"🗑️ `{name}` otonom radardan çıkarıldı.", parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Radarda böyle bir cihaz bulunamadı.")


async def list_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    devices = load_devices()
    if not devices:
        await update.message.reply_text("📭 Sistemde izlenen cihaz yok.")
        return

    msg = "📋 **İzlenen Kritik Donanımlar:**\n\n"
    for name, info in devices.items():
        durum = status_memory.get(name, "Bilinmiyor")
        ikon = "🟢" if durum == "ONLINE" else "🔴"
        msg += f"{ikon} **{name}**\nIP: `{info['ip']}`\nMAC: `{info['mac']}`\n\n"

    await update.message.reply_text(msg, parse_mode="Markdown")


def main():
    # Telegram uygulamasını oluştur
    app = Application.builder().token(TOKEN).build()

    # Arka plan görevini (10 saniyede bir tarama) Telegram JobQueue ile döngüye sok
    app.job_queue.run_repeating(monitor_loop, interval=10, first=1)

    # Komutları bağla
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ekle", add_cmd))
    app.add_handler(CommandHandler("sil", remove_cmd))
    app.add_handler(CommandHandler("liste", list_cmd))

    print("🦅 NetSentinel V2 Başlatıldı! Telegram'dan komut bekliyor...")

    # Botu çalıştır (Aynı anda hem mesajları dinler hem de 10 saniyede bir cihazları pingler)
    app.run_polling()


if __name__ == "__main__":
    main()