import json
import numpy as np
import pandas as pd


class JarvisTradeAnalyzer:

  def __init__(self, df: pd.DataFrame, swing_length: int = 5):
    """
        df: DataFrame ที่มีคอลัมน์ ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        swing_length: จำนวนแท่งเทียนซ้าย-ขวาที่ใช้หาจุด Swing High / Swing Low
        """
    self.df = df.copy().reset_index(drop=True)
    self.swing_length = swing_length

  def detect_swings(self):
    """1. หาจุด Swing High และ Swing Low"""
    n = self.swing_length
    self.df['swing_high'] = np.nan
    self.df['swing_low'] = np.nan

    for i in range(n, len(self.df) - n):
      if self.df['high'].iloc[i] == self.df['high'].iloc[i - n : i + n + 1].max():
        self.df.loc[i, 'swing_high'] = self.df['high'].iloc[i]
      if self.df['low'].iloc[i] == self.df['low'].iloc[i - n : i + n + 1].min():
        self.df.loc[i, 'swing_low'] = self.df['low'].iloc[i]

  def detect_smc_structure(self):
    """2. วิเคราะห์โครงสร้างตลาด (BOS, ChoCh) และ Fair Value Gap (FVG)"""
    self.detect_swings()
    highs = self.df.dropna(subset=['swing_high'])
    lows = self.df.dropna(subset=['swing_low'])

    structure_events = []
    trend = 'UNKNOWN'

    # ตรวจสอบ BOS / ChoCh เบื้องต้นจากจุด Swing ล่าสุด
    if len(highs) >= 2 and len(lows) >= 2:
      last_high, prev_high = (
          highs['swing_high'].iloc[-1],
          highs['swing_high'].iloc[-2],
      )
      last_low, prev_low = (
          lows['swing_low'].iloc[-1],
          lows['swing_low'].iloc[-2],
      )
      current_close = self.df['close'].iloc[-1]

      if current_close > last_high:
        event_type = 'BOS (Bullish)' if last_high > prev_high else 'ChoCh (Bullish)'
        trend = 'BULLISH'
        structure_events.append({'type': event_type, 'level': float(last_high)})
      elif current_close < last_low:
        event_type = 'BOS (Bearish)' if last_low < prev_low else 'ChoCh (Bearish)'
        trend = 'BEARISH'
        structure_events.append({'type': event_type, 'level': float(last_low)})

    # หา Fair Value Gap (FVG) 3 แท่งล่าสุด
    fvgs = []
    for i in range(2, len(self.df)):
      # Bullish FVG: Low แท่งปัจจุบัน > High แท่งก่อนหน้า 2 แท่ง
      if self.df['low'].iloc[i] > self.df['high'].iloc[i - 2]:
        fvgs.append({
            'type': 'Bullish FVG',
            'top': float(self.df['low'].iloc[i]),
            'bottom': float(self.df['high'].iloc[i - 2]),
            'index': int(i),
        })
      # Bearish FVG: High แท่งปัจจุบัน < Low แท่งก่อนหน้า 2 แท่ง
      elif self.df['high'].iloc[i] < self.df['low'].iloc[i - 2]:
        fvgs.append({
            'type': 'Bearish FVG',
            'top': float(self.df['low'].iloc[i - 2]),
            'bottom': float(self.df['high'].iloc[i]),
            'index': int(i),
        })

    return {
        'trend': trend,
        'structure_events': structure_events,
        'recent_fvg': fvgs[-3:] if fvgs else [],
    }

  def calculate_fibonacci_ote(self, trend: str):
    """3. คำนวณโซน Fibonacci OTE (0.618 - 0.786) และแผนเทรด Entry / SL / TP"""
    highs = self.df.dropna(subset=['swing_high'])
    lows = self.df.dropna(subset=['swing_low'])

    if highs.empty or lows.empty:
      return None

    swing_high = float(highs['swing_high'].iloc[-1])
    swing_low = float(lows['swing_low'].iloc[-1])
    diff = swing_high - swing_low

    if trend == 'BULLISH':
      entry_618 = swing_high - (diff * 0.618)
      entry_786 = swing_high - (diff * 0.786)
      sl = swing_low - (diff * 0.05)  # เผื่อไส้เทียนเล็กน้อย
      tp1 = swing_high
      tp2 = swing_high + (diff * 0.272)  # Fib Extension -0.272
      return {
          'direction': 'LONG',
          'ote_zone': [round(entry_786, 4), round(entry_618, 4)],
          'recommended_entry': round((entry_618 + entry_786) / 2, 4),
          'stop_loss': round(sl, 4),
          'take_profit_1': round(tp1, 4),
          'take_profit_2': round(tp2, 4),
      }
    elif trend == 'BEARISH':
      entry_618 = swing_low + (diff * 0.618)
      entry_786 = swing_low + (diff * 0.786)
      sl = swing_high + (diff * 0.05)
      tp1 = swing_low
      tp2 = swing_low - (diff * 0.272)
      return {
          'direction': 'SHORT',
          'ote_zone': [round(entry_618, 4), round(entry_786, 4)],
          'recommended_entry': round((entry_618 + entry_786) / 2, 4),
          'stop_loss': round(sl, 4),
          'take_profit_1': round(tp1, 4),
          'take_profit_2': round(tp2, 4),
      }
    return None

  def estimate_elliott_wave(self):
    """4. ประเมินลำดับคลื่น Elliott Wave (1-2-3-4-5) จากจุด Swing"""
    swings = []
    for idx, row in self.df.iterrows():
      if not np.isnan(row['swing_high']):
        swings.append({'index': idx, 'type': 'H', 'price': float(row['swing_high'])})
      elif not np.isnan(row['swing_low']):
        swings.append({'index': idx, 'type': 'L', 'price': float(row['swing_low'])})

    # ดึงจุดกลับตัว 6 จุดล่าสุดเพื่อเช็กโครงสร้าง 5 คลื่น (0 -> 1 -> 2 -> 3 -> 4 -> 5)
    if len(swings) < 6:
      return {'status': 'Not enough swing points for 5-wave count'}

    w = swings[-6:]
    # ตรวจสอบรูปแบบ Impulse ขาขึ้น (L - H - L - H - L - H)
    if [x['type'] for x in w] == ['L', 'H', 'L', 'H', 'L', 'H']:
      w1 = w[1]['price'] - w[0]['price']
      w3 = w[3]['price'] - w[2]['price']
      w5 = w[5]['price'] - w[4]['price']
      # กฎพื้นฐานของ Elliott Wave: Wave 2 ไม่ต่ำกว่าจุดเริ่ม Wave 1 และ Wave 3 ไม่สั้นที่สุด
      if (
          w[2]['price'] > w[0]['price']
          and w[4]['price'] > w[1]['price']
          and not (w3 < w1 and w3 < w5)
      ):
        return {
            'pattern': 'Bullish 5-Wave Impulse Completed (Expecting ABC Correction)',
            'waves': w,
        }

    return {
        'pattern': 'Developing / Corrective Structure',
        'recent_swings': w[-4:],
    }

  def generate_jarvis_report(self):
    """รวมผลวิเคราะห์ทั้งหมดเป็น JSON เพื่อให้ Local AI / Jarvis นำไปใช้งานต่อ"""
    smc = self.detect_smc_structure()
    fib_plan = self.calculate_fibonacci_ote(smc['trend'])
    ew = self.estimate_elliott_wave()

    report = {
        'current_price': float(self.df['close'].iloc[-1]),
        'smc_analysis': smc,
        'trading_plan': fib_plan,
        'elliott_wave': ew,
    }
    return json.dumps(report, indent=2, ensure_ascii=False)


# --- ตัวอย่างการทดสอบรันสคริปต์ ---
if __name__ == '__main__':
  # จำลองข้อมูลราคา 50 แท่งเทียน
  np.random.seed(42)
  prices = 2600 + np.cumsum(np.random.randn(50) * 5)
  sample_df = pd.DataFrame({
      'timestamp': pd.date_range('2026-01-01', periods=50, freq='15min'),
      'open': prices,
      'high': prices + np.random.uniform(1, 5, 50),
      'low': prices - np.random.uniform(1, 5, 50),
      'close': prices + np.random.uniform(-2, 2, 50),
      'volume': np.random.randint(100, 1000, 50),
  })

  analyzer = JarvisTradeAnalyzer(sample_df, swing_length=3)
  print(analyzer.generate_jarvis_report())
