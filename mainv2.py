import os
import requests
from dotenv import load_dotenv
from telegram import Update,InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler,ContextTypes

#LOAD VAULT
load_dotenv()
HELIUS_KEY = os.getenv("HELIUS_API_Key")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

#HELPER: FETCHES TOKEN NAME AND SYMBOL
def get_token_metadata(mint):
    url = f"https://mainnet.helius-rpc.com/?api-key={HELIUS_KEY}"
    payload = {
        "jsonrpc" : "2.0",
        "id" : "text",
        "method" : "getAsset",
        "params" : {"id" : mint}
    }
    try:
        res = requests.post(url, json=payload).json()
        metadata = res.get("result", {}).get("content", {}).get("metadata", {})
        return metadata.get("symbol", "Unknown")
    except:
        return "TOKEN"
    
#HELPER: FETCH TOTAL SUPPLY
def get_total_supply(mint):
    url = f"https://mainnet.helius-rpc.com/?api-key={HELIUS_KEY}"
    payload = {"jsonrpc": "2.0", "id" : 1, "method": "getTokenSupply", "params": [mint]}
    try:
        res = requests.post(url, json=payload).json()
        return res.get("result", {}).get("value", {}).get("uiAmount", 0)
    except: return 0

#GENERATING OUR REPORT TEXT

def generate_audit_report(mint):
    symbol = get_token_metadata(mint)
    url = f"https://mainnet.helius-rpc.com/?api-key={HELIUS_KEY}"
    payload = {"jsonrpc" : "2.0", "id" : 1, "method" : "getTokenLargestAccounts", "params" : [mint]}

    supply = get_total_supply(mint)
    res = requests.post(url, json=payload).json()
    holders = res.get("result", {}).get("value", [])

    if not holders or supply == 0:
        return "❌ Audit Failed. Check Contact Address"
    
    cumulative_percent = 0
    #THE HEADER SYMBOL
    header = f"<b>${symbol}</b> - <code>{mint[:6]}...{mint[-4:]}</code>\n\n"

    #the table
    table = "<pre>"
    table += f"{'RANK':<6} {'WALLET':<10} {'PERCENTAGE':<12}\n"
    table += "-" * 30 + "\n"

    for i, holder in enumerate(holders[:10]):
        addr = holder.get("address")
        amt = holder.get("uiAmount", 0)
        per = (amt / supply) * 100
        cumulative_percent += per


        sign = "✅"
        if per > 5: sign = "⚠️"
        if per > 10: sign = "🚨"

        table += f"#{i+1:<5} {addr[:6]}... {per:>6.2f}% {sign}\n"
    
    threat = "Healthy Distribution"
    threat_sign = "✅"
    if cumulative_percent > 30:
        threat = "Medium Risk"; threat_sign = "⚠️"
    if cumulative_percent > 50:
        threat = "RUG RISK"; threat_sign = "🚨"

    table += "-" *30 + "</pre>\n"
    footer = f"<b>Total Percentage: {cumulative_percent:.2f}% - {threat_sign} {threat} </b>"

    return header + table + footer

#BOT COMMAND

async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Usage: /scan [Contact Address]")
        return
    
    mint = context.args[0]
    await update.message.reply_text(f"Sentinel Trench: Auditing {mint[:8]}...")
    report_text = generate_audit_report(mint)

    #the rerfreshbutton
    keyboard = [[InlineKeyboardButton("🔃 REFRESH AUDIT", callback_data=f"refresh_{mint}")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(report_text, reply_markup = reply_markup, parse_mode= "HTML")

#refresh button handler

async def handle_refresh(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    mint = query.data.replace("refresh_", "")
    new_report = generate_audit_report(mint)

    #update existing data w new one
    keyboard = [[InlineKeyboardButton("🔃 REFRESH AUDIT", callback_data=f"refresh_{mint}")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(new_report, reply_markup=reply_markup, parse_mode= "HTML")

if __name__ == "__main__" : 
    print ("SENTINEL TRENCH V2 IS LIVE....")
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("scan", scan))
    app.add_handler(CallbackQueryHandler(handle_refresh)) 

    app.run_polling()