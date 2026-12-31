import os
import time
import threading
import requests
from flask import Flask
from tradingview_ta import TA_Handler, Interval

# --- টেলিগ্রাম সেটিংস ---
BOT_TOKEN = "8556635425:AAEwEk4jvnCoYroJ99-4VGB-cdF_xd2Uaj8"
CHAT_ID = "8004678751"

PAIRS = [
    "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", 
    "USDCAD", "USDCHF", "EURGBP", "EURJPY", "GBPJPY"
]

TIMEFRAME = Interval.INTERVAL_1_MINUTE

def send_telegram_alert(pair, action, rsi, price):
    emoji = "🟢 BUY (CALL)" if action == "BUY" else "🔴 SELL (PUT)"
    message = (
        f"🚨 <b>QUOTEX SIGNAL ALERT</b> 🚨\n\n"
        f"📊 <b>Pair:</b> {pair}\n"
        f"🎯 <b>Action:</b> {emoji}\n"
        f"⏰ <b>Timeframe:</b> 1 Minute\n"
        f"📈 <b>Price:</b> {price}\n"
        f"📉 <b>RSI:</b> {round(rsi, 2) if rsi else 'N/A'}\n\n"
        f"⚡ <i>Enter immediately on current candle!</i>"
    )
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message, "parse_mode": "HTML"}
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Error sending message: {e}")

last_signals = {}

def scan_markets():
    print("Market scanner started...")
    while True:
        for pair in PAIRS:
            try:
                handler = TA_Handler(
                    symbol=pair,
                    exchange="FX_IDC",
                    screener="forex",
                    interval=TIMEFRAME
                )
                analysis = handler.get_analysis()
                indicators = analysis.indicators
                
                rsi = indicators.get("RSI")
                price = indicators.get("close")
                recommendation = analysis.summary.get("RECOMMENDATION")

                signal = None
                if recommendation == "STRONG_BUY" and rsi and rsi < 35:
                    signal = "BUY"
                elif recommendation == "STRONG_SELL" and rsi and rsi > 65:
                    signal = "SELL"

                current_time = time.time()
                if signal:
                    last_time = last_signals.get(pair, 0)
                    if current_time - last_time > 120:
                        send_telegram_alert(pair, signal, rsi, price)
                        last_signals[pair] = current_time
                        print(f"[{pair}] {signal} Alert Sent!")

            except Exception:
                pass
            
            time.sleep(1)

        time.sleep(15)

app = Flask(__name__)

@app.route('/')
def home():
    return "Quotex Signal Scanner is Running 24/7!"

# ব্যাকগ্রাউন্ড স্ক্যানার চালু
threading.Thread(target=scan_markets, daemon=True).start()

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)
