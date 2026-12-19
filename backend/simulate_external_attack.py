import time, json, urllib.request

attacks = [
    {"id": "EXT-901", "recipient": "Shell Relay #4", "amount": 9850, "risk": 88, "signal": "Bot Paste + Structuring"},
    {"id": "EXT-902", "recipient": "Quick Exit Hub", "amount": 9900, "risk": 92, "signal": "4-Hop Mule Exit"},
]

print("🚨 External Attack Simulator Active (Zero Customer Panic)...\n")
for a in attacks:
    print(f"[SENT] {a['id']} → {a['recipient']} | ₹{a['amount']} | Risk {a['risk']}/100 ({a['signal']})")
    time.sleep(0.8)
print("\n✓ Done. Open the Company Console → click 'Investigate' to rotate the 3D Hidden Network Graph.")