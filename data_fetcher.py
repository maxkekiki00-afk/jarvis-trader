import pandas as pd
import yfinance as yf


def fetch_market_data(
    symbol: str = 'NVDA', period: str = '1mo', interval: str = '1h'
) -> pd.DataFrame:
  """
    ดึงข้อมูลแท่งเทียน (OHLCV) จาก Yahoo Finance
    symbol: ชื่อสินทรัพย์ เช่น 'NVDA', 'AAPL', 'TSLA' (หุ้นอเมริกา), 'GC=F' (ทองคำ), 'BTC-USD' (บิตคอยน์)
    period: ช่วงเวลาย้อนหลัง เช่น '5d', '1mo', '3mo', '6mo', '1y'
    interval: ไทม์เฟรม เช่น '15m', '1h', '4h', '1d'
    """
  try:
    ticker = yf.Ticker(symbol)
    df = ticker.history(period=period, interval=interval)

    if df.empty:
      raise ValueError(
          f"ไม่พบข้อมูลสำหรับ '{symbol}' กรุณาตรวจสอบชื่อย่อสินทรัพย์อีกครั้ง"
      )

    df = df.reset_index()

    # ปรับชื่อคอลัมน์ให้เป็นมาตรฐานเดียวกันทั้งหมด
    rename_map = {
        'Date': 'timestamp',
        'Datetime': 'timestamp',
        'Open': 'open',
        'High': 'high',
        'Low': 'low',
        'Close': 'close',
        'Volume': 'volume',
    }
    df = df.rename(columns=rename_map)

    required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
    df = df[required_cols].dropna().reset_index(drop=True)
    return df

  except Exception as e:
    raise RuntimeError(f'เกิดข้อผิดพลาดในการดึงข้อมูลกราฟ: {str(e)}')
