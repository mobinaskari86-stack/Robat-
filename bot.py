import logging, os
from telegram import Update
from telegram.ext import (Application, CommandHandler, CallbackQueryHandler,
                          MessageHandler, filters, ContextTypes)
from handlers.registration import (registration_handler, got_gender, got_orientation,
                                   GENDER, ORIENTATION)
from handlers.menu import main_menu, main_menu_keyboard
from handlers.profile import show_my_profile, toggle_city, toggle_gallery_privacy
from handlers.search import search_nearby_start, search_nearby_gender, search_nearby_age, search_random
from handlers.social import (send_chat_request, respond_chat_request, block_user_action,
                             view_gallery_request, respond_gallery_request)
from handlers.gallery import show_my_gallery, request_add_photo, receive_gallery_photo
from handlers.posts import show_posts, view_profile_from_post, start_create_post, receive_post_content
from handlers.admin import admin_panel, admin_panel_cb, is_admin
from database import is_bot_enabled

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

async def check_bot_enabled(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """میدلور برای چک کردن وضعیت ربات"""
    if not is_bot_enabled() and not is_admin(update.effective_user.id):
        if update.callback_query:
            await update.callback_query.answer("⛔️ ربات موقتاً غیرفعال است.", show_alert=True)
        elif update.message:
            await update.message.reply_text("⛔️ ربات موقتاً غیرفعال است.")
        return False
    return True

async def handle_photo_or_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مسیریابی عکس/متن بسته به وضعیت کاربر (گالری یا پست)"""
    if not await check_bot_enabled(update, context):
        return
    if context.user_data.get('awaiting_gallery_photo'):
        await receive_gallery_photo(update, context)
    elif context.user_data.get('awaiting_post'):
        await receive_post_content(update, context)

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # ثبت‌نام
    app.add_handler(registration_handler)
    app.add_handler(CallbackQueryHandler(got_gender, pattern="^gender_"))
    app.add_handler(CallbackQueryHandler(got_orientation, pattern="^orient_"))

    # ادمین
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CallbackQueryHandler(admin_panel_cb, pattern="^admin_"))

    # منو
    app.add_handler(CallbackQueryHandler(main_menu, pattern="^main_menu$"))

    # پروفایل
    app.add_handler(CallbackQueryHandler(show_my_profile, pattern="^my_profile$"))
    app.add_handler(CallbackQueryHandler(toggle_city, pattern="^toggle_city$"))
    app.add_handler(CallbackQueryHandler(toggle_gallery_privacy, pattern="^toggle_gallery_privacy$"))

    # جستجو
    app.add_handler(CallbackQueryHandler(search_nearby_start, pattern="^search_nearby$"))
    app.add_handler(CallbackQueryHandler(search_nearby_gender, pattern="^nearby_gender_"))
    app.add_handler(CallbackQueryHandler(search_nearby_age, pattern="^nearby_age_"))
    app.add_handler(CallbackQueryHandler(search_random, pattern="^search_random$"))

    # اجتماعی (چت، بلاک، گالری)
    app.add_handler(CallbackQueryHandler(send_chat_request, pattern="^chatreq_"))
    app.add_handler(CallbackQueryHandler(respond_chat_request, pattern="^(acceptchat_|rejectchat_)"))
    app.add_handler(CallbackQueryHandler(block_user_action, pattern="^block_"))
    app.add_handler(CallbackQueryHandler(view_gallery_request, pattern="^viewgallery_"))
    app.add_handler(CallbackQueryHandler(respond_gallery_request, pattern="^(acceptgallery_|rejectgallery_)"))

    # گالری
    app.add_handler(CallbackQueryHandler(show_my_gallery, pattern="^my_gallery$"))
    app.add_handler(CallbackQueryHandler(request_add_photo, pattern="^add_gallery_photo$"))

    # پست‌ها
    app.add_handler(CallbackQueryHandler(show_posts, pattern="^posts_"))
    app.add_handler(CallbackQueryHandler(view_profile_from_post, pattern="^viewprofile_"))
    app.add_handler(CallbackQueryHandler(start_create_post, pattern="^create_post$"))

    # دریافت عکس/متن برای گالری یا پست (خارج از مراحل ثبت‌نام)
    app.add_handler(MessageHandler((filters.PHOTO | filters.VIDEO | filters.TEXT) & ~filters.COMMAND, handle_photo_or_text))

    print("✅ ربات دوست‌یابی شروع به کار کرد!")
    app.run_polling()

if __name__ == "__main__":
    main()
