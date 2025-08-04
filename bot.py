import os
import logging
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler
)

# Konfiguratsiyani yuklash
load_dotenv()
BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_IDS = [int(id.strip()) for id in os.getenv('ADMIN_IDS').split(',') if id.strip().isdigit()]

# Debug uchun konsolga chiqaramiz
print(f"Bot token: {BOT_TOKEN}")
print(f"Admin IDlar: {ADMIN_IDS}")

# Ma'lumotlar saqlash
REQUIRED_CHANNELS = set()
PRIVATE_CHANNELS = set()

# Holatlar
ADD_CHANNEL, REMOVE_CHANNEL, ADD_PRIVATE, REMOVE_PRIVATE = range(4)

# Log konfiguratsiyasi
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def is_admin(user_id: int) -> bool:
    """Foydalanuvchi admin ekanligini tekshiradi"""
    print(f"Tekshirilayotgan ID: {user_id} | Admin IDlar: {ADMIN_IDS}")  # Debug uchun
    return user_id in ADMIN_IDS

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin panelni ko'rsatish"""
    user_id = update.effective_user.id
    print(f"Admin panelga kirish urinishi: {user_id}")  # Debug uchun
    
    if not is_admin(user_id):
        await update.message.reply_text("Sizga ruxsat yo'q!")
        return

    keyboard = [
        [
            InlineKeyboardButton("Majburiy kanal qo'shish", callback_data='add_channel'),
            InlineKeyboardButton("Majburiy kanalni o'chirish", callback_data='remove_channel')
        ],
        [
            InlineKeyboardButton("Yopiq kanal qo'shish", callback_data='add_private'),
            InlineKeyboardButton("Yopiq kanalni o'chirish", callback_data='remove_private')
        ],
        [
            InlineKeyboardButton("Statistika", callback_data='stats')
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = "📊 Admin Panel\n\n"
    text += f"🔹 Majburiy kanallar: {len(REQUIRED_CHANNELS)}\n"
    text += f"🔸 Yopiq kanallar: {len(PRIVATE_CHANNELS)}"
    
    await update.message.reply_text(text, reply_markup=reply_markup)

# ... (qolgan funksiyalar o'zgarmagan holda qoladi)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start buyrug'i uchun handler"""
    user_id = update.effective_user.id
    if is_admin(user_id):
        await admin_panel(update, context)
    else:
        await update.message.reply_text("Salom! Bu bot faqat adminlar uchun.")

def main():
    """Botni ishga tushirish"""
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Start buyrug'i
    application.add_handler(CommandHandler('start', start))
    
    # Admin buyruqlari
    application.add_handler(CommandHandler('admin', admin_panel))
    
    # Conversation handlerlar
    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(button_handler)],
        states={
            ADD_CHANNEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_channel)],
            REMOVE_CHANNEL: [CallbackQueryHandler(remove_channel)],
            ADD_PRIVATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_private)],
            REMOVE_PRIVATE: [CallbackQueryHandler(remove_private)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    application.add_handler(conv_handler)
    
    # Statistikalar
    application.add_handler(CommandHandler('stats', admin_panel))
    
    # Botni ishga tushirish
    application.run_polling()

if __name__ == '__main__':
    main()
