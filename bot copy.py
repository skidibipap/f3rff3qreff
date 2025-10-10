import os
import re
import asyncio
from pathlib import Path
from pyrogram import Client, filters
from pyrogram.types import Message

from VidozaCLI.vidoza_downloader.downloader import VideqDownloader
from VidozaCLI.vidoza_downloader.logger import setup_logger
from VidozaCLI.vidoza_downloader import network

# -------------------
# PETUNJUK ISI KONFIGURASI (API TELEGRAM)
# -------------------
API_ID   = 26897407       # GANTI dengan API ID milikmu (integer)
API_HASH = "12a64ff561876136623f2a452338e51f"   # GANTI dengan API HASH milikmu (string)
BOT_TOKEN = "7931465858:AAHSjqk6Y5tjMd19Bf2f87zBRNnHlyNA05c"     # GANTI dengan BOT TOKEN dari @BotFather

DOWNLOAD_TEMP = Path("temp_video_dl")
DOWNLOAD_TEMP.mkdir(parents=True, exist_ok=True)

# Logger
logger = setup_logger(verbose=False)

# Regex baru: menangkap semua tautan domain mirip videq/vidoza dengan/atau tanpa http(s)://
# Contoh yang dideteksi: https://videq.tel/d/1a2b3c; videq.cc/d/1a2b3c; vidoza.fit/embed-xxxxx; dst.
URL_PATTERN = re.compile(r"(?:https?://)?((?:videq|vidoeq|vidoza)[.-][a-z]+(?:\.[a-z]+)*(?:/[^\s]+)?)", re.IGNORECASE)
DOMAIN_UTAMA = "videq-r.com"

# Fungsi mengubah semua link videq/vidoza menjadi domain utama
# Apapun domain/prefix/protokolnya, akan diubah jadi https://videq-r.com/path
# Akan cari path saja, domain berapapun diabaikan
# Contoh: videq.cc/d/1a2b3c -> https://videq-r.com/d/1a2b3c
#         https://vidoza.net/embed-xxxx -> https://videq-r.com/embed-xxxx

def fix_domain(relative_link: str) -> str:
    # relative_link sudah pasti mulai dari domain, misal: videq.cc/d/abc
    # ambil path di belakang domain
    parts = relative_link.split("/", 1)
    if len(parts) > 1:
        path = "/" + parts[1]
    else:
        path = ""
    return f"https://{DOMAIN_UTAMA}{path}"

# Inisialisasi Pyrogram
app = Client(
    "videq_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN
)

@app.on_message(filters.text & filters.private)
async def auto_download_handler(client: Client, message: Message):
    # Temukan semua link dengan atau tanpa http(s) dari pesan
    matches = URL_PATTERN.findall(message.text)
    if not matches:
        await message.reply("⚠️ Tidak ditemukan link yang valid di pesan kamu! Kirimkan link video (pakai atau tanpa http(s)).")
        return
    await message.reply(f"🔍 Ditemukan {len(matches)} link. Proses download dimulai!")

    async with await network.get_session() as session:
        downloader = VideqDownloader(
            session=session,
            download_path=DOWNLOAD_TEMP,
            logger=logger
        )
        for idx, orig_link in enumerate(matches):
            url = fix_domain(orig_link) # force menjadi domain utama format absolut
            await message.reply(f"⏳ [{idx+1}/{len(matches)}] Download: {url}\nMohon tunggu...")
            try:
                await downloader.download_video_from_url(url)
                video_files = sorted(DOWNLOAD_TEMP.glob("*.mp4"), key=os.path.getmtime, reverse=True)
                if not video_files:
                    await message.reply(f"❌ [{idx+1}] Gagal unduh, file tidak ditemukan! Link: {url}")
                    continue
                file_path = video_files[0]
                await message.reply(f"📤 [{idx+1}] Upload ke Telegram...")
                await message.reply_video(
                    video=str(file_path),
                    caption=f"Berhasil: {url}"
                )
                try:
                    file_path.unlink()
                except Exception:
                    pass
            except Exception as e:
                await message.reply(f"❌ [{idx+1}] Error link: {url}\nKeterangan: {e}")
                for vid in DOWNLOAD_TEMP.glob("*.mp4"):
                    try: vid.unlink()
                    except: pass

if __name__ == "__main__":
    print("Bot berjalan... Kirim link apapun model videq/vidoza baik dengan atau tanpa https, akan diproses!")
    app.run()