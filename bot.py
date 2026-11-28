
import os
import requests
import pandas as pd

DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")

COINS = [
    "ETHUSDT", "SOLUSDT", "FETUSDT", "RENDERUSDT", "NEARUSDT",
    "INJUSDT", "AVAXUSDT", "LINKUSDT", "SUIUSDT", "AAVEUSDT",
    "TAOUSDT", "ARBUSDT"
]

def get_klines(symbol, interval, limit=60):
    url = f"https://binance.vision{symbol}&interval={interval}&limit={limit}"
    data = requests.get(url, timeout=10).json()
    df = pd.DataFrame(data, columns=['time','open','high','low','close','vol','ct','qv','tr','tb','tq','ig'])
    for col in ['open', 'high', 'low', 'close', 'vol']:
        df[col] = df[col].astype(float)
    return df

def calc_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def send_discord(msg):
    if not DISCORD_WEBHOOK_URL:
        print("Error: DISCORD_WEBHOOK_URL set nahi hai!")
        return
    for i in range(0, len(msg), 1900):
        requests.post(DISCORD_WEBHOOK_URL, json={"content": msg[i:i+1900]})

btc_4h = get_klines("BTCUSDT", "4h", 30)
btc_4h['rsi'] = calc_rsi(btc_4h['close'])
btc_price = btc_4h['close'].iloc[-1]
btc_rsi = btc_4h['rsi'].iloc[-1]
btc_24h_chg = ((btc_price - btc_4h['close'].iloc[-7]) / btc_4h['close'].iloc[-7]) * 100

if btc_rsi < 35 or btc_24h_chg < -3.0:
    send_discord(f"⚠️ **BTC UNSAFE**\nBTC: `${btc_price}` | 24h: `{round(btc_24h_chg,2)}%` | RSI: `{round(btc_rsi,1)}`\n🛑 Altcoin entries SKIP karein.")
else:
    alerts = []
    for coin in COINS:
        try:
            df1w = get_klines(coin, "1w", 15)
            weekly_high = df1w['high'].iloc[-6:-1].max()
            df4h = get_klines(coin, "4h", 50)
            df4h['rsi'] = calc_rsi(df4h['close'])
            df4h['mb'] = df4h['close'].rolling(20).mean()
            df4h['std'] = df4h['close'].rolling(20).std()
            df4h['dn'] = df4h['mb'] - (2 * df4h['std'])
            df4h['vol_avg'] = df4h['vol'].rolling(10).mean()

            price = df4h['close'].iloc[-1]
            rsi = df4h['rsi'].iloc[-1]
            bb_dn = df4h['dn'].iloc[-1]
            vol_spike = df4h['vol'].iloc[-1] > (df4h['vol_avg'].iloc[-1] * 0.9)
            room_pct = ((weekly_high - price) / price) * 100

            if rsi < 40 and price <= (bb_dn * 1.02) and room_pct >= 7.5 and vol_spike:
                sl = round(price * 0.975, 4)
                tp1 = round(price * 1.035, 4)
                be = round(price * 1.005, 4)
                tp2 = round(price * 1.060, 4)
                alerts.append(
                    f"🎯 **A+ SPOT SWING: {coin}**\n"
                    f"• **Entry:** `${price}`\n"
                    f"• **4H RSI:** `{round(rsi,1)}` | **1W Room:** `+{round(room_pct,1)}%`\n"
                    f"• **SL (-2.5%):** `${sl}`\n"
                    f"• **TP1 (+3.5%):** `${tp1}` (Move SL to `${be}`)\n"
                    f"• **TP2 (+6.0%):** `${tp2}`"
                )
        except Exception as e:
            print(f"Error {coin}: {e}")

    if alerts:
        send_discord(f"🟢 **BTC SAFE** (`${btc_price}`)\n\n" + "\n\n".join(alerts))
    else:
        print("Market safe hai, lekin abhi koi coin A+ setup par nahi aaya.")
