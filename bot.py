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
ADMIN_IDS = [int(id) for id in os.getenv('ADMIN_IDS').split(',')]

# Ma'lumotlar saqlash (asl loyihada DB ishlatishingiz kerak)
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
    return user_id in ADMIN_IDS

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin panelni ko'rsatish"""
    if not is_admin(update.effective_user.id):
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

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inline tugmalarni boshqarish"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(query.from_user.id):
        await query.edit_message_text("Sizga ruxsat yo'q!")
        return
    
    if query.data == 'add_channel':
        await query.edit_message_text("Majburiy obuna kanalini @username ko'rinishida yuboring:")
        return ADD_CHANNEL
    elif query.data == 'remove_channel':
        await show_channels_to_remove(query, REQUIRED_CHANNELS, "Majburiy kanallar")
        return REMOVE_CHANNEL
    elif query.data == 'add_private':
        await query.edit_message_text("Yopiq kanalni @username ko'rinishida yuboring:")
        return ADD_PRIVATE
    elif query.data == 'remove_private':
        await show_channels_to_remove(query, PRIVATE_CHANNELS, "Yopiq kanallar")
        return REMOVE_PRIVATE
    elif query.data == 'stats':
        text = "📈 Bot statistikasi\n\n"
        text += f"🔹 Majburiy kanallar soni: {len(REQUIRED_CHANNELS)}\n"
        text += f"🔸 Yopiq kanallar soni: {len(PRIVATE_CHANNELS)}"
        await query.edit_message_text(text)

async def show_channels_to_remove(query, channels, title):
    """O'chirish uchun kanallar ro'yxatini ko'rsatish"""
    if not channels:
        await query.edit_message_text(f"{title} ro'yxati bo'sh")
        return
    
    keyboard = []
    for channel in channels:
        keyboard.append([InlineKeyboardButton(channel, callback_data=f"remove_{channel}")])
    
    keyboard.append([InlineKeyboardButton("🔙 Orqaga", callback_data='back')])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(f"O'chirish uchun {title.lower()}ni tanlang:", reply_markup=reply_markup)

async def add_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Majburiy kanal qo'shish"""
    channel = update.message.text.strip()
    if not channel.startswith('@'):
        await update.message.reply_text("Iltimos, kanalni @username ko'rinishida yuboring!")
        return ADD_CHANNEL
    
    REQUIRED_CHANNELS.add(channel)
    await update.message.reply_text(f"{channel} majburiy kanallar ro'yxatiga qo'shildi!")
    return ConversationHandler.END

async def remove_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Majburiy kanalni o'chirish"""
    query = update.callback_query
    channel = query.data.replace('remove_', '')
    
    if channel in REQUIRED_CHANNELS:
        REQUIRED_CHANNELS.remove(channel)
        await query.edit_message_text(f"{channel} majburiy kanallar ro'yxatidan o'chirildi!")
    else:
        await query.edit_message_text("Kanal topilmadi!")
    
    return ConversationHandler.END

async def add_private(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yopiq kanal qo'shish"""
    channel = update.message.text.strip()
    if not channel.startswith('@'):
        await update.message.reply_text("Iltimos, kanalni @username ko'rinishida yuboring!")
        return ADD_PRIVATE
    
    PRIVATE_CHANNELS.add(channel)
    await update.message.reply_text(f"{channel} yopiq kanallar ro'yxatiga qo'shildi!")
    return ConversationHandler.END

async def remove_private(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yopiq kanalni o'chirish"""
    query = update.callback_query
    channel = query.data.replace('remove_', '')
    
    if channel in PRIVATE_CHANNELS:
        PRIVATE_CHANNELS.remove(channel)
        await query.edit_message_text(f"{channel} yopiq kanallar ro'yxatidan o'chirildi!")
    else:
        await query.edit_message_text("Kanal topilmadi!")
    
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Conversationni bekor qilish"""
    await update.message.reply_text('Amal bekor qilindi!')
    return ConversationHandler.END

def main():
    """Botni ishga tushirish"""
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Admin buyruqlari
    application.add_handler(CommandHandler('admin', admin_panel, filters=filters.User(ADMIN_IDS)))
    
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
    application.add_handler(CommandHandler('stats', admin_panel, filters=filters.User(ADMIN_IDS)))
    
    # Botni ishga tushirish
    application.run_polling()

if __name__ == '__main__':
    main()
