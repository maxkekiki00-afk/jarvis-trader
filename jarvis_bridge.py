import json
import requests


def ask_jarvis(
    analysis_json: str,
    symbol: str,
    model_name: str = "qwen2.5:7b",
    ollama_url: str = "http://localhost:11434/api/generate",
) -> str:
  """
    ส่งผลวิเคราะห์กราฟให้ Local AI (Ollama) สรุปเป็นแผนเทรดภาษาไทย
    หากยังไม่ได้เปิด Ollama ระบบจะสร้างบทสรุปอัตโนมัติแทนเพื่อไม่ให้แอปค้าง
    """
  data = json.loads(analysis_json)
  smc = data.get("smc_analysis", {})
  plan = data.get("trading_plan")
  ew = data.get("elliott_wave", {})
  price = data.get("current_price", 0)

  prompt = f"""คุณคือ Jarvis ผู้ช่วยวิเคราะห์กราฟเทคนิคส่วนตัว
จงสรุปข้อมูลวิเคราะห์กราฟของ {symbol} (ราคาปัจจุบัน: {price}) ต่อไปนี้ให้เป็นแผนเทรดภาษาไทยที่กระชับ อ่านง่าย ตรงประเด็น:
- แนวโน้มโครงสร้างตลาด (SMC): {smc}
- แผนเทรด Fibonacci OTE: {plan}
- โครงสร้างคลื่น Elliott Wave: {ew}
"""

  try:
    response = requests.post(
        ollama_url,
        json={"model": model_name, "prompt": prompt, "stream": False},
        timeout=5,
    )
    if response.status_code == 200:
      return response.json().get("response", "ไม่สามารถอ่านคำตอบจาก Jarvis ได้")
  except Exception:
    pass

  # ระบบสรุปอัตโนมัติ (Fallback) กรณีรันบนมือถือ/คลาวด์ที่ไม่ได้เปิด Ollama ไว้
  trend = smc.get("trend", "UNKNOWN")
  fvg_count = len(smc.get("recent_fvg", []))
  ew_pattern = ew.get("pattern", "กำลังฟอร์มตัว")

  summary = [
      f"### 🤖 รายงานวิเคราะห์กราฟ {symbol} (ราคาปัจจุบัน: {price:,.2f})",
      f"- **โครงสร้างตลาด (SMC):** แนวโน้มหลักเป็น **{trend}** (พบโซน FVG ล่าสุด {fvg_count} จุด)",
      f"- **คลื่น Elliott Wave:** {ew_pattern}",
  ]

  if plan:
    summary.append(f"- **คำแนะนำแผนเทรด ({plan['direction']}):**")
    summary.append(
        f"  - 🎯 **จุดเข้า (Entry):** `{plan['recommended_entry']}` (โซน OTE: {plan['ote_zone'][0]} - {plan['ote_zone'][1]})"
    )
    summary.append(f"  - 🛑 **ตัดขาดทุน (SL):** `{plan['stop_loss']}`")
    summary.append(
        f"  - 💰 **เป้าหมายทำกำไร:** TP1 = `{plan['take_profit_1']}` | TP2 = `{plan['take_profit_2']}`"
    )
  else:
    summary.append(
        "- **แผนเทรด:** กราฟยังไม่เกิดการเบรกโครงสร้าง (BOS/ChoCh) ที่ชัดเจน แนะนำรอจังหวะเลือกทางก่อน"
    )

  return "\n".join(summary)
