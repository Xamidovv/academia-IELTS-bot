# main.py — Academia IELTS Bot + FastAPI web server
#
# Ikki rejimda ishlaydi:
#   1) WEBHOOK_URL .env da to'ldirilgan bo'lsa  → FastAPI + webhook
#      (Render / Railway serveriga yuklaganda)
#   2) WEBHOOK_URL bo'sh bo'lsa                 → oddiy polling
#      (lokal ishlab chiqish uchun, hech narsa o'zgartirmasdan)
#
# main.py run qilinganda:
#   - http://localhost:8000/        → sizning HTML sahifangiz
#   - http://localhost:8000/health  → bot holati
#   - Telegram webhook:             → /webhook/bot

import asyncio
import logging
import sys
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from aiogram.webhook.aiohttp_server import SimpleRequestHandler

import config as cfg
from database.db import (
    init_db, seed_static_courses, sync_english_courses,
    seed_default_news, purge_non_english_courses,
)
from handlers import (
    start, courses, admin, referral, profile,
    lang_help, success_trial, ai_chat, news_admin,
)
from middlewares.subscription import SubscriptionMiddleware

# ── HTML sahifasini bir marta o'qib xotirada saqlaymiz ─────────────────
_HTML_FILE = Path(__file__).parent / "static_page.html"
_HTML_CONTENT: str = ""
if _HTML_FILE.exists():
    _HTML_CONTENT = _HTML_FILE.read_text(encoding="utf-8")
else:
    _HTML_CONTENT = "<h1>Academia IELTS</h1><p>Sahifa topilmadi.</p>"

# ── FastAPI ilovasi ─────────────────────────────────────────────────────
app = FastAPI(docs_url=None, redoc_url=None)  # Swagger o'chirilgan

@app.get("/", response_class=HTMLResponse)
async def index():
    """Asosiy sahifa — sizning HTML-landing page."""
    return HTMLResponse(content=_HTML_CONTENT)

@app.get("/health")
async def health():
    """Render / Railway uchun health-check."""
    return {"status": "ok", "bot": cfg.BOT_USERNAME}

# ── Logging ─────────────────────────────────────────────────────────────
def setup_logging():
    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    logging.basicConfig(
        level=logging.INFO,
        format=fmt,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(cfg.LOG_FILE, encoding="utf-8"),
        ],
    )
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)

# ── Bot va Dispatcher ────────────────────────────────────────────────────
def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.middleware(SubscriptionMiddleware())
    dp.callback_query.middleware(SubscriptionMiddleware())
    dp.include_router(lang_help.router)
    dp.include_router(start.router)
    dp.include_router(courses.router)
    dp.include_router(admin.router)
    dp.include_router(referral.router)
    dp.include_router(profile.router)
    dp.include_router(success_trial.router)
    dp.include_router(news_admin.router)
    dp.include_router(ai_chat.router)   # eng oxirida — AI fallback
    return dp

async def setup_bot_commands(bot: Bot, log):
    commands = [
        BotCommand(command="start",   description="🚀 Botni ishga tushirish"),
        BotCommand(command="lang",    description="🌐 Tilni tanlash"),
        BotCommand(command="help",    description="🆘 Yordam"),
        BotCommand(command="profile", description="👤 Shaxsiy kabinet"),
        BotCommand(command="admin",   description="🎛 Admin panel"),
    ]
    try:
        await bot.set_my_commands(commands)
        log.info("✅ Bot komandalar o'rnatildi")
    except Exception as e:
        log.warning(f"Komandalar o'rnatishda xato: {e}")

async def setup_db(log):
    await init_db()
    await seed_static_courses()
    await sync_english_courses()
    await purge_non_english_courses()
    await seed_default_news()
    log.info("✅ Baza tayyor")

# ── WEBHOOK rejimi ───────────────────────────────────────────────────────
async def on_startup(bot: Bot, dp: Dispatcher, log):
    await setup_db(log)
    await setup_bot_commands(bot, log)
    webhook_url = cfg.WEBHOOK_URL.rstrip("/") + cfg.WEBHOOK_PATH
    await bot.set_webhook(webhook_url, drop_pending_updates=True)
    log.info(f"🔗 Webhook o'rnatildi: {webhook_url}")

async def on_shutdown(bot: Bot, log):
    await bot.delete_webhook()
    await bot.session.close()
    log.info("🛑 Bot to'xtatildi.")

def run_webhook(log):
    bot = Bot(
        token=cfg.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = build_dispatcher()

    # aiogram webhook handleri FastAPI routeriga ulanadi
    handler = SimpleRequestHandler(dispatcher=dp, bot=bot)

    @app.on_event("startup")
    async def _startup():
        await on_startup(bot, dp, log)

    @app.on_event("shutdown")
    async def _shutdown():
        await on_shutdown(bot, log)

    @app.post(cfg.WEBHOOK_PATH)
    async def webhook_endpoint(request: Request):
        return await handler.handle(request)

    log.info(f"🌐 FastAPI server port={cfg.SERVER_PORT} da ishga tushmoqda...")
    uvicorn.run(app, host="0.0.0.0", port=cfg.SERVER_PORT)

# ── POLLING rejimi (bot + FastAPI bir vaqtda) ───────────────────────────
async def run_polling(log):
    bot = Bot(
        token=cfg.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = build_dispatcher()
    await setup_db(log)
    await setup_bot_commands(bot, log)
    await bot.delete_webhook(drop_pending_updates=True)
    log.info("🚀 Polling + FastAPI bir vaqtda ishga tushdi...")

    # uvicorn serverini fon vazifasi sifatida ishga tushiramiz
    server_config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=cfg.SERVER_PORT,
        log_level="warning",   # uvicorn loglari kamroq chiqsin
    )
    server = uvicorn.Server(server_config)

    async def _run_server():
        await server.serve()

    # Bot polling va web server bir vaqtda, parallel ishlaydi
    polling_task = asyncio.create_task(dp.start_polling(bot))
    server_task  = asyncio.create_task(_run_server())

    log.info(f"🌐 HTML sahifa: http://localhost:{cfg.SERVER_PORT}")

    try:
        await asyncio.gather(polling_task, server_task)
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        polling_task.cancel()
        server.should_exit = True
        await bot.session.close()
        log.info("🛑 Bot va server to'xtatildi.")


# ── ENTRY POINT ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    setup_logging()
    log = logging.getLogger(__name__)
    log.info(f"📋 ADMIN_GROUP_ID = {cfg.ADMIN_GROUP_ID}")
    log.info(f"📋 CHANNEL_ID     = {cfg.CHANNEL_ID}")
    log.info(f"📋 BOT_USERNAME   = {cfg.BOT_USERNAME}")

    if cfg.WEBHOOK_URL:
        # Server (Render / Railway) — webhook + FastAPI
        log.info("⚙️  WEBHOOK rejimi tanlandi")
        run_webhook(log)
    else:
        # Lokal — polling + FastAPI bir vaqtda
        log.info("⚙️  POLLING rejimi tanlandi (WEBHOOK_URL bo'sh)")
        asyncio.run(run_polling(log))
