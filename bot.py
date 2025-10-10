import os
import re
import asyncio
from pathlib import Path
from pyrogram import Client, filters
from pyrogram.types import Message
from dotenv import load_dotenv  # Untuk baca file .env

from VidozaCLI.vidoza_downloader.downloader import VideqDownloader
from VidozaCLI.vidoza_downloader.logger import setup_logger
from VidozaCLI.vidoza_downloader import network

# Baca variabel lingkungan (bisa juga dari file .env di lokal, atau environment di Koyeb)
load_dotenv()  # Agar jika lokal ada file .env tetap otomatis terisi

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH")
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not API_ID or not API_HASH or not BOT_TOKEN:
    raise Exception("API_ID, API_HASH, dan BOT_TOKEN wajib diisi via environment variable atau file .env!")

DOWNLOAD_TEMP = Path("temp_video_dl")
DOWNLOAD_TEMP.mkdir(parents=True, exist_ok=True)

logger = setup_logger(verbose=False)

general_url_regex = re.compile(r"(?:https?://)?([\w.-]+\.[a-zA-Z]{2,})(/[^\s]*)", re.IGNORECASE)
DOMAIN_UTAMA = "videq-r.com"

def paksa_domain_ke_utama(match_tuple):
    path = match_tuple[1]
    if not path.startswith('/'):
        path = '/' + path
    return f"https://{DOMAIN_UTAMA}{path}"

app = Client(
    "videq_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN
)

@app.on_message(filters.text & filters.private)
async def auto_download_handler(client: Client, message: Message):
    matches = general_url_regex.findall(message.text)
    if not matches:
        await message.reply("⚠️ Tidak ditemukan link apapun! Kirim link video model apapun ke sini.")
        return
    await message.reply(f"🔍 Ada {len(matches)} link terdeteksi, semua akan dipaksa ke domain utama videq-r.com!")

    async with await network.get_session() as session:
        downloader = VideqDownloader(
            session=session,
            download_path=DOWNLOAD_TEMP,
            logger=logger
        )
        for idx, match in enumerate(matches):
            url = paksa_domain_ke_utama(match)
            await message.reply(f"⏳ [{idx+1}/{len(matches)}] Download: {url}")
            try:
                await downloader.download_video_from_url(url)
                video_files = sorted(DOWNLOAD_TEMP.glob("*.mp4"), key=os.path.getmtime, reverse=True)
                if not video_files:
                    await message.reply(f"❌ [{idx+1}] Gagal unduh, file tidak ditemukan! Link: {url}")
                    continue
                file_path = video_files[0]
                file_size = file_path.stat().st_size
                if file_size == 0:
                    await message.reply(f"❌ [{idx+1}] File download kosong/gagal. Link: {url}")
                    file_path.unlink(missing_ok=True)
                    continue
                max_size = 500 * 1024 * 1024  # 500MB
                if file_size > max_size:
                    await message.reply(f"❌ [{idx+1}] Gagal upload: File lebih dari 500MB (>500MB tidak didukung bot)! File dihapus otomatis.")
                    file_path.unlink(missing_ok=True)
                    continue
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
    print("Bot berjalan full power! Kirim link video model apapun, bot akan auto-proses!")
    app.run()