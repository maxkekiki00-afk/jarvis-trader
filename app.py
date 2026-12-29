import json
from data_fetcher import fetch_market_data
from jarvis_bridge import ask_jarvis
import plotly.graph_objects as go
import streamlit as st
from trade_analyzer import JarvisTradeAnalyzer

st.set_page_config(page_title='Jarvis AI Trader', page_icon='📈', layout='wide')

st.title('📈 Jarvis AI Chart Analysis')
st.caption(
    'ระบบวิเคราะห์โครงสร้างกราฟ SMC, Fibonacci OTE และ Elliott Wave อัตโนมัติ'
)

# แถบตั้งค่าด้านบน (เหมาะสำหรับหน้าจอมือถือ)
col1, col2, col3 = st.columns([2, 1, 1])
with col1:
  symbol = (
      st.text_input(
          'ชื่อสินทรัพย์ (เช่น NVDA, AAPL, TSLA, GC=F, BTC-USD)', value='NVDA'
      )
      .upper()
      .strip()
  )
with col2:
  interval = st.selectbox('ไทม์เฟรม', ['15m', '1h', '1d'], index=1)
with col3:
  period = st.selectbox('ข้อมูลย้อนหลัง', ['5d', '1mo', '3mo', '6mo'], index=1)

swing_len = st.slider(
    'ความละเอียดจุด Swing (ค่ามาก = มองภาพใหญ่)', min_value=2, max_value=10, value=4
)

if st.button('✨ AI Analysis (วิเคราะห์กราฟ)', type='primary', use_container_width=True):
  with st.spinner(f'Jarvis กำลังดึงข้อมูลและวิเคราะห์กราฟ {symbol}...'):
    try:
      # 1. ดึงข้อมูลราคา
      df = fetch_market_data(symbol=symbol, period=period, interval=interval)

      # 2. ประมวลผลด้วยสมองกลวิเคราะห์กราฟ
      analyzer = JarvisTradeAnalyzer(df, swing_length=swing_len)
      report_json = analyzer.generate_jarvis_report()
      report = json.loads(report_json)

      # 3. วาดกราฟแท่งเทียนด้วย Plotly
      fig = go.Figure(
          data=[
              go.Candlestick(
                  x=analyzer.df['timestamp'],
                  open=analyzer.df['open'],
                  high=analyzer.df['high'],
                  low=analyzer.df['low'],
                  close=analyzer.df['close'],
                  name=symbol,
              )
          ]
      )

      # วาดกล่อง Fair Value Gap (FVG)
      for fvg in report['smc_analysis']['recent_fvg']:
        idx = fvg['index']
        start_time = analyzer.df['timestamp'].iloc[max(0, idx - 2)]
        end_time = analyzer.df['timestamp'].iloc[-1]
        color = (
            'rgba(0, 255, 136, 0.2)'
            if 'Bullish' in fvg['type']
            else 'rgba(255, 75, 75, 0.2)'
        )
        fig.add_shape(
            type='rect',
            x0=start_time,
            x1=end_time,
            y0=fvg['bottom'],
            y1=fvg['top'],
            fillcolor=color,
            line=dict(width=0),
        )

      # วาดเส้นแผนเทรด Entry / SL / TP จาก Fibonacci OTE
      plan = report.get('trading_plan')
      if plan:
        fig.add_hline(
            y=plan['recommended_entry'],
            line_dash='dash',
            line_color='#00BFFF',
            annotation_text=f"Entry: {plan['recommended_entry']}",
        )
        fig.add_hline(
            y=plan['stop_loss'],
            line_dash='dot',
            line_color='#FF4B4B',
            annotation_text=f"SL: {plan['stop_loss']}",
        )
        fig.add_hline(
            y=plan['take_profit_1'],
            line_dash='dash',
            line_color='#00FF88',
            annotation_text=f"TP1: {plan['take_profit_1']}",
        )
        fig.add_hline(
            y=plan['take_profit_2'],
            line_dash='dash',
            line_color='#00CC66',
            annotation_text=f"TP2: {plan['take_profit_2']}",
        )

      fig.update_layout(
          title=f'{symbol} ({interval}) - AI Technical Structure',
          xaxis_rangeslider_visible=False,
          template='plotly_dark',
          height=500,
          margin=dict(l=10, r=10, t=40, b=10),
      )

      st.plotly_chart(fig, use_container_width=True)

      # 4. แสดงคำอธิบายแผนการเทรดจาก Jarvis
      jarvis_summary = ask_jarvis(report_json, symbol)
      st.info(jarvis_summary)

      with st.expander('ดูข้อมูลดิบ (JSON) สำหรับส่งต่อให้ Local AI'):
        st.json(report)

    except Exception as e:
      st.error(f'เกิดข้อผิดพลาด: {str(e)}')
